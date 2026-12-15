"""Monitor webcam head orientation and emit distraction events."""

from __future__ import annotations

import logging
import math
import threading
import time
from pathlib import Path
from typing import Callable, Optional

import cv2
import mediapipe as mp
import numpy as np


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration defaults
# ---------------------------------------------------------------------------

DEFAULT_MODEL_PATH = "face_landmarker.task"
DEFAULT_CAMERA_INDEX = 0
DEFAULT_YAW_THRESHOLD_DEGREES = 20.0
DEFAULT_CHECK_INTERVAL_SECONDS = 0.5
DEFAULT_DISTRACTION_DURATION_SECONDS = 3.0


# ---------------------------------------------------------------------------
# MediaPipe / OpenCV configuration
# ---------------------------------------------------------------------------

POSE_LANDMARK_INDICES = (
    1,      # Nose tip
    152,    # Chin
    33,     # Left eye outer corner
    263,    # Right eye outer corner
    61,     # Left mouth corner
    291,    # Right mouth corner
)


MODEL_POINTS_3D = np.array(
    [
        (0.0, 0.0, 0.0),
        (0.0, -330.0, -65.0),
        (-225.0, 170.0, -135.0),
        (225.0, 170.0, -135.0),
        (-150.0, -150.0, -125.0),
        (150.0, -150.0, -125.0),
    ],
    dtype=np.float64,
)


BaseOptions = mp.tasks.BaseOptions
FaceLandmarker = mp.tasks.vision.FaceLandmarker
FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode


# ---------------------------------------------------------------------------
# Head-pose helper functions
# ---------------------------------------------------------------------------

def build_camera_matrix(
    frame_width: int,
    frame_height: int,
) -> np.ndarray:
    """Build a simple pinhole camera matrix from the frame size."""

    focal_length = float(frame_width)

    center_x = frame_width / 2.0
    center_y = frame_height / 2.0

    return np.array(
        [
            [focal_length, 0.0, center_x],
            [0.0, focal_length, center_y],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )


def landmarks_to_image_points(
    landmarks: list,
    frame_width: int,
    frame_height: int,
) -> np.ndarray:
    """Convert normalized MediaPipe landmarks to 2D pixel coordinates."""

    points = []

    for index in POSE_LANDMARK_INDICES:
        landmark = landmarks[index]

        points.append(
            (
                landmark.x * frame_width,
                landmark.y * frame_height,
            )
        )

    return np.array(
        points,
        dtype=np.float64,
    )


def rotation_matrix_to_euler_degrees(
    rotation_matrix: np.ndarray,
) -> tuple[float, float, float]:
    """Convert a rotation matrix to pitch, yaw, and roll in degrees."""

    sy = math.sqrt(
        rotation_matrix[0, 0] * rotation_matrix[0, 0]
        + rotation_matrix[1, 0] * rotation_matrix[1, 0]
    )

    singular = sy < 1e-6

    if not singular:

        pitch = math.atan2(
            rotation_matrix[2, 1],
            rotation_matrix[2, 2],
        )

        yaw = math.atan2(
            -rotation_matrix[2, 0],
            sy,
        )

        roll = math.atan2(
            rotation_matrix[1, 0],
            rotation_matrix[0, 0],
        )

    else:

        pitch = math.atan2(
            -rotation_matrix[1, 2],
            rotation_matrix[1, 1],
        )

        yaw = math.atan2(
            -rotation_matrix[2, 0],
            sy,
        )

        roll = 0.0

    return (
        math.degrees(pitch),
        math.degrees(yaw),
        math.degrees(roll),
    )


def estimate_yaw_degrees(
    landmarks: list,
    frame_width: int,
    frame_height: int,
) -> Optional[float]:
    """Estimate head yaw using OpenCV solvePnP."""

    if frame_width <= 0 or frame_height <= 0:
        return None

    image_points = landmarks_to_image_points(
        landmarks,
        frame_width,
        frame_height,
    )

    camera_matrix = build_camera_matrix(
        frame_width,
        frame_height,
    )

    dist_coeffs = np.zeros(
        (4, 1),
        dtype=np.float64,
    )

    try:

        success, rotation_vector, _translation_vector = cv2.solvePnP(
            MODEL_POINTS_3D,
            image_points,
            camera_matrix,
            dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE,
        )

    except cv2.error as exc:

        logger.error(
            "solvePnP failed: %s",
            exc,
        )

        return None

    if not success:
        return None

    rotation_matrix, _ = cv2.Rodrigues(
        rotation_vector
    )

    _pitch, yaw, _roll = rotation_matrix_to_euler_degrees(
        rotation_matrix
    )

    return yaw


def resolve_model_path(
    model_path: str,
) -> Path:
    """Resolve the Face Landmarker model path."""

    path = Path(model_path)

    if path.is_file():
        return path

    project_root = Path(__file__).resolve().parent

    return project_root / model_path


# ---------------------------------------------------------------------------
# Attention monitoring thread
# ---------------------------------------------------------------------------

class AttentionThread(threading.Thread):
    """Background thread for continuous webcam attention monitoring."""

    def __init__(
        self,
        on_distraction: Callable[[float], None],
        on_attention: Optional[
            Callable[[str, float], None]
        ] = None,
        model_path: str = DEFAULT_MODEL_PATH,
        camera_index: int = DEFAULT_CAMERA_INDEX,
        yaw_threshold_degrees: float = DEFAULT_YAW_THRESHOLD_DEGREES,
        check_interval_seconds: float = DEFAULT_CHECK_INTERVAL_SECONDS,
        distraction_duration_seconds: float = (
            DEFAULT_DISTRACTION_DURATION_SECONDS
        ),
    ) -> None:

        # Run independently in the background.
        super().__init__(
            name="AttentionThread",
            daemon=True,
        )

        self._on_distraction = on_distraction
        self._on_attention = on_attention

        self._model_path = model_path
        self._camera_index = camera_index

        self._yaw_threshold_degrees = (
            yaw_threshold_degrees
        )

        self._check_interval_seconds = (
            check_interval_seconds
        )

        self._distraction_duration_seconds = (
            distraction_duration_seconds
        )

        # Thread control.
        self._stop_event = threading.Event()

        # Signals that camera + Face Landmarker are ready.
        self._ready_event = threading.Event()

        # Camera resource.
        self._cap: Optional[
            cv2.VideoCapture
        ] = None

        # MediaPipe resource.
        self._landmarker: Optional[
            FaceLandmarker
        ] = None

        # Distraction state.
        self._away_since: Optional[float] = None
        self._distraction_fired = False

    # -----------------------------------------------------------------------
    # Thread entry point
    # -----------------------------------------------------------------------

    def run(self) -> None:
        """Run camera monitoring until stop() is requested."""

        logger.info(
            "Attention thread starting."
        )

        # ---------------------------------------------------------------
        # Open camera
        # ---------------------------------------------------------------

        if not self._open_camera():

            logger.error(
                "Attention thread could not start because camera failed."
            )

            return

        # ---------------------------------------------------------------
        # Load Face Landmarker
        # ---------------------------------------------------------------

        if not self._open_landmarker():

            logger.error(
                "Attention thread could not start because "
                "Face Landmarker failed."
            )

            self._release_resources()

            return

        # Camera + MediaPipe are now ready.
        self._ready_event.set()

        logger.info(
            "Attention thread is ready."
        )

        # ---------------------------------------------------------------
        # Start monitoring
        # ---------------------------------------------------------------

        session_start = time.monotonic()

        next_check_at = session_start

        logger.info(
            "Attention monitoring started "
            "(yaw threshold=%.1f deg, check every %.1fs)",
            self._yaw_threshold_degrees,
            self._check_interval_seconds,
        )

        try:

            while not self._stop_event.is_set():

                now = time.monotonic()

                # Maintain the configured checking interval.
                if now < next_check_at:

                    time.sleep(
                        min(
                            0.05,
                            next_check_at - now,
                        )
                    )

                    continue

                next_check_at = (
                    now + self._check_interval_seconds
                )

                elapsed_seconds = (
                    now - session_start
                )

                timestamp_ms = int(
                    elapsed_seconds * 1000
                )

                # -------------------------------------------------------
                # Read webcam frame
                # -------------------------------------------------------

                frame = self._read_frame()

                if frame is None:
                    continue

                # -------------------------------------------------------
                # Detect face landmarks
                # -------------------------------------------------------

                result = self._detect_landmarks(
                    frame,
                    timestamp_ms,
                )

                if result is None:
                    continue

                frame_height, frame_width = frame.shape[:2]

                # -------------------------------------------------------
                # Evaluate attention
                # -------------------------------------------------------

                self._evaluate_attention(
                    result,
                    elapsed_seconds,
                    frame_width,
                    frame_height,
                )

        except Exception as exc:

            logger.exception(
                "Unexpected error in attention thread: %s",
                exc,
            )

        finally:

            self._release_resources()

            logger.info(
                "Attention monitoring stopped."
            )

    # -----------------------------------------------------------------------
    # Thread control
    # -----------------------------------------------------------------------

    def stop(self) -> None:
        """Request the attention thread to stop."""

        logger.info(
            "Stopping attention thread."
        )

        self._stop_event.set()

    def wait_until_ready(
        self,
        timeout: float = 15.0,
    ) -> bool:
        """Wait until camera and Face Landmarker are ready."""

        return self._ready_event.wait(
            timeout
        )

    # -----------------------------------------------------------------------
    # Camera
    # -----------------------------------------------------------------------

    def _open_camera(self) -> bool:
        """Open the webcam."""

        try:

            self._cap = cv2.VideoCapture(
                self._camera_index
            )

        except Exception as exc:

            logger.error(
                "Could not initialise camera %d: %s",
                self._camera_index,
                exc,
            )

            return False

        if not self._cap.isOpened():

            logger.error(
                "Could not open camera index %d",
                self._camera_index,
            )

            self._release_resources()

            return False

        logger.info(
            "Camera opened on index %d",
            self._camera_index,
        )

        return True

    # -----------------------------------------------------------------------
    # MediaPipe
    # -----------------------------------------------------------------------

    def _open_landmarker(self) -> bool:
        """Load the MediaPipe Face Landmarker model."""

        model_file = resolve_model_path(
            self._model_path
        )

        if not model_file.is_file():

            logger.error(
                "Face landmarker model not found: %s",
                model_file,
            )

            return False

        options = FaceLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=str(model_file)
            ),
            running_mode=VisionRunningMode.VIDEO,
            num_faces=1,
        )

        try:

            self._landmarker = (
                FaceLandmarker.create_from_options(
                    options
                )
            )

        except Exception as exc:

            logger.error(
                "Failed to load Face Landmarker from %s: %s",
                model_file,
                exc,
            )

            return False

        logger.info(
            "Face Landmarker loaded from %s",
            model_file,
        )

        return True

    # -----------------------------------------------------------------------
    # Camera frame
    # -----------------------------------------------------------------------

    def _read_frame(
        self,
    ) -> Optional[cv2.typing.MatLike]:
        """Read one frame from the webcam."""

        if self._cap is None:
            return None

        try:

            ret, frame = self._cap.read()

        except Exception as exc:

            logger.error(
                "Camera read failed: %s",
                exc,
            )

            return None

        if not ret or frame is None:

            logger.warning(
                "Could not read a frame from the camera."
            )

            return None

        return frame

    # -----------------------------------------------------------------------
    # Face detection
    # -----------------------------------------------------------------------

    def _detect_landmarks(
        self,
        frame: cv2.typing.MatLike,
        timestamp_ms: int,
    ):
        """Run Face Landmarker on one frame."""

        if self._landmarker is None:
            return None

        try:

            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB,
            )

            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=rgb_frame,
            )

            return self._landmarker.detect_for_video(
                mp_image,
                timestamp_ms,
            )

        except Exception as exc:

            logger.error(
                "Face Landmarker detection failed: %s",
                exc,
            )

            return None

    # -----------------------------------------------------------------------
    # Attention evaluation
    # -----------------------------------------------------------------------

    def _evaluate_attention(
        self,
        result,
        elapsed_seconds: float,
        frame_width: int,
        frame_height: int,
    ) -> None:
        """Evaluate whether the user is looking away."""

        if not result.face_landmarks:

            logger.debug(
                "No face detected; skipping attention sample."
            )

            return

        yaw_degrees = estimate_yaw_degrees(
            result.face_landmarks[0],
            frame_width,
            frame_height,
        )

        if yaw_degrees is None:

            logger.debug(
                "Head pose estimation failed; "
                "skipping attention sample."
            )

            return

        is_looking_away = (
            abs(yaw_degrees)
            > self._yaw_threshold_degrees
        )

        logger.info(
            "Estimated yaw=%.1f deg, looking away=%s",
            yaw_degrees,
            is_looking_away,
        )

        # ---------------------------------------------------------------
        # Attention callback
        # ---------------------------------------------------------------

        if self._on_attention is not None:

            status = (
                "Looking away"
                if is_looking_away
                else "Focused"
            )

            try:

                self._on_attention(
                    status,
                    yaw_degrees,
                )

            except Exception as exc:

                logger.error(
                    "on_attention callback failed: %s",
                    exc,
                )

        # ---------------------------------------------------------------
        # User is focused
        # ---------------------------------------------------------------

        if not is_looking_away:

            if self._away_since is not None:

                logger.debug(
                    "User returned to acceptable head orientation."
                )

            self._away_since = None
            self._distraction_fired = False

            return

        # ---------------------------------------------------------------
        # User is looking away
        # ---------------------------------------------------------------

        now = time.monotonic()

        if self._away_since is None:

            self._away_since = now

            logger.debug(
                "Potential distraction started."
            )

            return

        away_duration = (
            now - self._away_since
        )

        # ---------------------------------------------------------------
        # Sustained distraction detected
        # ---------------------------------------------------------------

        if (
            not self._distraction_fired
            and away_duration
            >= self._distraction_duration_seconds
        ):

            self._distraction_fired = True

            logger.info(
                "Distraction detected after %.1fs away "
                "(yaw=%.1f deg)",
                away_duration,
                yaw_degrees,
            )

            try:

                self._on_distraction(
                    elapsed_seconds
                )

            except Exception as exc:

                logger.error(
                    "on_distraction callback failed: %s",
                    exc,
                )

    # -----------------------------------------------------------------------
    # Resource cleanup
    # -----------------------------------------------------------------------

    def _release_resources(self) -> None:
        """Release webcam and Face Landmarker resources."""

        # ---------------------------------------------------------------
        # Close MediaPipe
        # ---------------------------------------------------------------

        if self._landmarker is not None:

            landmarker = self._landmarker

            self._landmarker = None

            try:

                landmarker.close()

            except Exception as exc:

                logger.error(
                    "Error closing Face Landmarker: %s",
                    exc,
                )

        # ---------------------------------------------------------------
        # Release camera
        # ---------------------------------------------------------------

        if self._cap is not None:

            cap = self._cap

            self._cap = None

            try:

                cap.release()

            except Exception as exc:

                logger.error(
                    "Error releasing camera: %s",
                    exc,
                )
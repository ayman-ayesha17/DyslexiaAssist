"""Standalone visual test for the attention monitoring module."""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp

# Allow importing attention.py from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from attention import AttentionThread, estimate_yaw_degrees


MODEL_PATH = Path(__file__).resolve().parent.parent / "face_landmarker.task"
CAMERA_INDEX = 0
YAW_THRESHOLD = 20.0


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    if not MODEL_PATH.is_file():
        print(f"FAIL: Face Landmarker model not found: {MODEL_PATH}")
        return

    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        print("FAIL: Could not open camera")
        return

    print("Camera opened successfully.")
    print("Look directly at the camera.")
    print("Then turn your head clearly to the left and right.")
    print("Press Q to quit.")

    BaseOptions = mp.tasks.BaseOptions
    FaceLandmarker = mp.tasks.vision.FaceLandmarker
    FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
    RunningMode = mp.tasks.vision.RunningMode

    options = FaceLandmarkerOptions(
        base_options=BaseOptions(
            model_asset_path=str(MODEL_PATH)
        ),
        running_mode=RunningMode.VIDEO,
        num_faces=1,
    )

    try:
        with FaceLandmarker.create_from_options(options) as landmarker:

            print("Face Landmarker loaded successfully.")

            start_time = time.monotonic()
            frame_count = 0

            while True:
                ret, frame = cap.read()

                if not ret:
                    print("FAIL: Could not read camera frame")
                    break

                frame_height, frame_width = frame.shape[:2]

                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB,
                )

                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb_frame,
                )

                # MediaPipe VIDEO mode requires strictly increasing timestamps.
                timestamp_ms = int(
                    (time.monotonic() - start_time) * 1000
                )

                # Guarantee monotonic timestamps even if two frames
                # happen to receive the same millisecond timestamp.
                if timestamp_ms <= frame_count:
                    timestamp_ms = frame_count + 1

                frame_count = timestamp_ms

                result = landmarker.detect_for_video(
                    mp_image,
                    timestamp_ms,
                )

                status = "NO FACE"
                yaw_text = "---"

                if result.face_landmarks:

                    yaw = estimate_yaw_degrees(
                        result.face_landmarks[0],
                        frame_width,
                        frame_height,
                    )

                    if yaw is not None:
                        yaw_text = f"{yaw:6.1f}"

                        if abs(yaw) > YAW_THRESHOLD:
                            status = "DISTRACTED"
                        else:
                            status = "ATTENTIVE"

                # Display status on camera window.
                cv2.putText(
                    frame,
                    f"Yaw: {yaw_text} degrees",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2,
                )

                cv2.putText(
                    frame,
                    f"Status: {status}",
                    (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2,
                )

                cv2.imshow(
                    "Attention Test",
                    frame,
                )

                print(
                    f"\rYaw: {yaw_text} degrees | "
                    f"Status: {status}",
                    end="",
                    flush=True,
                )

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

    except Exception as exc:
        print(f"\nFAIL: Attention visual test failed: {exc}")
        return

    finally:
        cap.release()
        cv2.destroyAllWindows()

    print()
    print("PASS: Attention visual test completed")


if __name__ == "__main__":
    main()
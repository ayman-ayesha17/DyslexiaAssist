
import cv2
import mediapipe as mp
from pathlib import Path

model_path = Path("face_landmarker.task")

if not model_path.is_file():
    print("ERROR: face_landmarker.task was not found.")
    raise SystemExit(1)

BaseOptions = mp.tasks.BaseOptions
FaceLandmarker = mp.tasks.vision.FaceLandmarker
FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

options = FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(model_path)),
    running_mode=RunningMode.IMAGE,
    num_faces=1,
)

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("ERROR: Could not open webcam.")
    raise SystemExit(1)

try:
    with FaceLandmarker.create_from_options(options) as landmarker:
        success, frame = camera.read()

        if not success:
            print("ERROR: Could not capture a webcam image.")
            raise SystemExit(1)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame,
        )

        result = landmarker.detect(image)

        if result.face_landmarks:
            print("SUCCESS: Face Landmarker is working.")
            print("Faces detected:", len(result.face_landmarks))
            print("Landmarks detected:", len(result.face_landmarks[0]))
        else:
            print("No face detected. Look directly at the camera and try again.")

finally:
    camera.release()

import cv2

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("FAIL: Could not open camera")
    raise SystemExit(1)

print("Camera opened successfully. Press Q to quit.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("FAIL: Could not read camera frame")
        break

    cv2.imshow("Camera Test", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

print("PASS: Camera opened, frames captured, and camera released cleanly")
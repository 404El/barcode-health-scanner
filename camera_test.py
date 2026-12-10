import cv2


cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    raise SystemExit("Couldn't open camera. Try changing 0 to 1.")

while True:
    ok, frame = cap.read()       
    if not ok:
        print("Couldn't read a frame from the camera.")
        break

    cv2.imshow("Camera test - press q to quit", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
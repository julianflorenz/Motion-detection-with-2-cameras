# =====================================================================
# Quick camera test - finds which /dev/video indexes actually work.
# Run:  python3 test_cameras.py
# Use the working indexes in config.py CAMERAS.
# =====================================================================
import cv2

print("Scanning camera indexes 0-5...\n")
working = []
for i in range(6):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            h, w = frame.shape[:2]
            print(f"  index {i}: WORKING ({w}x{h})")
            working.append(i)
        else:
            print(f"  index {i}: opens but no frame")
    cap.release()

print(f"\nUsable camera indexes: {working}")
print("Put these in CAMERAS in config.py")

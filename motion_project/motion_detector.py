# =====================================================================
# Motion detection with 2 cameras
#
# - one thread per camera, each watching one room
# - detects motion using MOG2 background subtraction
# - logs OCCUPIED when users are detected in the room
# - logs VACATED when there is no motion for VACANT_AFTER_SECONDS
# - if motion is detected while NO class is scheduled in that room,
#   it saves a screenshot and logs UNSCHEDULED + a notification
#
# Run:   python3 motion_detector.py
# Stop:  Ctrl + C
# =====================================================================
import os
import time
import threading
import datetime

import cv2

import config
import db


class RoomMonitor(threading.Thread):
    def __init__(self, cam_index, room):
        super().__init__(daemon=True)
        self.cam_index = cam_index
        self.room = room
        self.occupied = False
        self.last_motion_time = None
        self.last_screenshot_time = 0
        self.running = True

    # ---------------- helpers ----------------
    def _open_camera(self):
        cap = cv2.VideoCapture(self.cam_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
        return cap

    def _save_screenshot(self, frame):
        os.makedirs(config.SCREENSHOT_DIR, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = f"{self.room}_cam{self.cam_index}_{stamp}.jpg"
        path = os.path.join(config.SCREENSHOT_DIR, fname)
        cv2.imwrite(path, frame)
        return path

    # ---------------- main loop ----------------
    def run(self):
        cap = self._open_camera()
        if not cap.isOpened():
            print(f"[cam{self.cam_index}] ERROR: cannot open camera "
                  f"(check index in config.py, run test_cameras.py)")
            return

        print(f"[cam{self.cam_index}] monitoring room {self.room}")
        backsub = cv2.createBackgroundSubtractorMOG2(
            history=500, varThreshold=25, detectShadows=True)

        # let the background model warm up
        warmup_until = time.time() + 3

        while self.running:
            ret, frame = cap.read()
            if not ret:
                print(f"[cam{self.cam_index}] frame grab failed, retrying...")
                time.sleep(1)
                cap.release()
                cap = self._open_camera()
                continue

            # --- motion detection ---
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (21, 21), 0)
            mask = backsub.apply(gray)
            # remove shadows (127) and noise
            _, mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)
            mask = cv2.dilate(mask, None, iterations=2)

            contours, _ = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            motion = any(cv2.contourArea(c) >= config.MIN_CONTOUR_AREA
                         for c in contours)

            now = time.time()
            if now < warmup_until:
                continue

            if motion:
                self.last_motion_time = now
                if not self.occupied:
                    # transition: room became occupied
                    self.occupied = True
                    course = db.scheduled_class_now(self.room)
                    if course:
                        db.log_motion(self.cam_index, self.room,
                                      "OCCUPIED", course_code=course)
                        db.add_notification(
                            f"Users detected in {self.room} "
                            f"(class {course} in session)")
                        print(f"[cam{self.cam_index}] OCCUPIED {self.room} "
                              f"- class {course}")
                    else:
                        # no class scheduled -> screenshot + alert
                        shot = None
                        if now - self.last_screenshot_time >= config.SCREENSHOT_COOLDOWN:
                            shot = self._save_screenshot(frame)
                            self.last_screenshot_time = now
                        db.log_motion(self.cam_index, self.room,
                                      "UNSCHEDULED", screenshot=shot)
                        db.add_notification(
                            f"ALERT: motion in {self.room} with NO class "
                            f"scheduled! Screenshot saved.")
                        print(f"[cam{self.cam_index}] UNSCHEDULED motion in "
                              f"{self.room} -> {shot}")
                else:
                    # still occupied; if unscheduled, keep taking periodic
                    # screenshots as evidence
                    if (db.scheduled_class_now(self.room) is None and
                            now - self.last_screenshot_time >= config.SCREENSHOT_COOLDOWN):
                        shot = self._save_screenshot(frame)
                        self.last_screenshot_time = now
                        db.log_motion(self.cam_index, self.room,
                                      "UNSCHEDULED", screenshot=shot)
                        print(f"[cam{self.cam_index}] periodic screenshot "
                              f"-> {shot}")
            else:
                # no motion in this frame
                if (self.occupied and self.last_motion_time and
                        now - self.last_motion_time >= config.VACANT_AFTER_SECONDS):
                    self.occupied = False
                    db.log_motion(self.cam_index, self.room, "VACATED")
                    db.add_notification(f"No users in {self.room} anymore.")
                    print(f"[cam{self.cam_index}] VACATED {self.room}")

            time.sleep(0.05)  # ~20 fps max, keeps the Pi cool

        cap.release()


def main():
    monitors = [RoomMonitor(c["index"], c["room"]) for c in config.CAMERAS]
    for m in monitors:
        m.start()

    print("Motion detection running on "
          f"{len(monitors)} camera(s). Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping...")
        for m in monitors:
            m.running = False
        time.sleep(1)


if __name__ == "__main__":
    main()

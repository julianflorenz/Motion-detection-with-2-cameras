# =====================================================================
# Enroll an admin's face + train the LBPH recognizer.
#
# 1. Detects the face with a Haar cascade (traditional method)
# 2. Saves 30 grayscale face samples to faces/<adminID>/
# 3. Re-trains the LBPH model over ALL enrolled admins
#
# Run:  python3 enroll_face.py          (needs a monitor / VNC for preview)
# =====================================================================
import os

import cv2
import numpy as np

import config
import db

CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

SAMPLES = 30


def capture_samples(admin_id):
    out_dir = os.path.join(config.FACES_DIR, admin_id)
    os.makedirs(out_dir, exist_ok=True)

    cap = cv2.VideoCapture(config.FACE_LOGIN_CAMERA)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    if not cap.isOpened():
        raise SystemExit("Cannot open camera for enrollment.")

    print(f"Capturing {SAMPLES} face samples. Look at the camera, "
          "move your head slightly. Press q to abort.")
    count = 0
    while count < SAMPLES:
        ret, frame = cap.read()
        if not ret:
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = CASCADE.detectMultiScale(gray, scaleFactor=1.2,
                                         minNeighbors=5, minSize=(80, 80))
        for (x, y, w, h) in faces[:1]:
            face = cv2.resize(gray[y:y + h, x:x + w], (200, 200))
            count += 1
            cv2.imwrite(os.path.join(out_dir, f"{count:03d}.jpg"), face)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, f"{count}/{SAMPLES}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        cv2.imshow("Enrollment - press q to abort", frame)
        if cv2.waitKey(100) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"Saved {count} samples to {out_dir}")


def train_all():
    """Re-train LBPH over every enrolled admin found in faces/."""
    conn = db.get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT adminID, face_label FROM admins "
                    "WHERE face_label IS NOT NULL")
        label_map = {r["adminID"]: r["face_label"] for r in cur.fetchall()}
    conn.close()

    images, labels = [], []
    for admin_id, label in label_map.items():
        folder = os.path.join(config.FACES_DIR, admin_id)
        if not os.path.isdir(folder):
            continue
        for f in os.listdir(folder):
            img = cv2.imread(os.path.join(folder, f), cv2.IMREAD_GRAYSCALE)
            if img is not None:
                images.append(img)
                labels.append(label)

    if not images:
        raise SystemExit("No face samples found - capture first.")

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(images, np.array(labels))
    os.makedirs(os.path.dirname(config.MODEL_PATH), exist_ok=True)
    recognizer.write(config.MODEL_PATH)
    print(f"Model trained on {len(images)} images "
          f"({len(set(labels))} admin(s)) -> {config.MODEL_PATH}")


def main():
    admin_id = input("Admin ID to enroll: ").strip()

    conn = db.get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT face_label FROM admins WHERE adminID=%s",
                    (admin_id,))
        row = cur.fetchone()
    conn.close()
    if not row:
        raise SystemExit("Admin not found - run create_admin.py first.")

    capture_samples(admin_id)
    train_all()


if __name__ == "__main__":
    main()

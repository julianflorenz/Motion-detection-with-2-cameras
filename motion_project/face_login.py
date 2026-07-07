# =====================================================================
# Face-recognition login (used by app.py).
# Grabs frames from the login camera for a few seconds and tries to
# recognize an enrolled admin with the trained LBPH model.
# =====================================================================
import os
import time

import cv2

import config
import db

CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def recognize_admin(timeout=6):
    """Return (adminID, name) if a face is recognized, else (None, reason)."""
    if not os.path.exists(config.MODEL_PATH):
        return None, "No trained face model. Run enroll_face.py first."

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(config.MODEL_PATH)

    # face_label -> admin
    conn = db.get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT adminID, name, face_label FROM admins "
                    "WHERE face_label IS NOT NULL")
        by_label = {r["face_label"]: r for r in cur.fetchall()}
    conn.close()

    cap = cv2.VideoCapture(config.FACE_LOGIN_CAMERA)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    if not cap.isOpened():
        return None, "Cannot open login camera."

    deadline = time.time() + timeout
    result, reason = None, "No recognized face detected."
    try:
        while time.time() < deadline:
            ret, frame = cap.read()
            if not ret:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = CASCADE.detectMultiScale(gray, scaleFactor=1.2,
                                             minNeighbors=5, minSize=(80, 80))
            for (x, y, w, h) in faces:
                face = cv2.resize(gray[y:y + h, x:x + w], (200, 200))
                label, confidence = recognizer.predict(face)
                # LBPH: LOWER confidence = better match
                if confidence <= config.LBPH_CONFIDENCE_MAX and label in by_label:
                    admin = by_label[label]
                    return (admin["adminID"], admin["name"]), None
            time.sleep(0.1)
    finally:
        cap.release()
    return result, reason

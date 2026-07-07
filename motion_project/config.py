# =====================================================================
# Central configuration - edit this to match your setup
# =====================================================================

# --- MariaDB (matches the 13-Step Setup Guide) ---
DB_HOST = "localhost"
DB_USER = "group1"          # your group user
DB_PASSWORD = "group1"      # your group user password
DB_NAME = "group1_db"       # your group database

# --- Cameras ---
# Each camera watches one room. index = /dev/video number.
# USB webcam #1 is usually index 0, USB webcam #2 is usually index 2
# (run:  ls /dev/video*  and test with test_cameras.py to confirm)
CAMERAS = [
    {"index": 0, "room": "IC1001"},
    {"index": 2, "room": "IC1002"},
]

FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# --- Motion detection tuning ---
MIN_CONTOUR_AREA = 1500     # smaller = more sensitive (raise if too many false alarms)
VACANT_AFTER_SECONDS = 30   # room is logged VACATED after this many secs of no motion
SCREENSHOT_COOLDOWN = 60    # min seconds between unscheduled-detection screenshots

# --- Paths ---
SCREENSHOT_DIR = "screenshots"
FACES_DIR = "faces"
MODEL_PATH = "models/face_trainer.yml"
LABELS_PATH = "models/labels.txt"

# --- Face login ---
FACE_LOGIN_CAMERA = 0       # camera used for admin face login
LBPH_CONFIDENCE_MAX = 70    # LBPH: lower = better match. Accept below this value.

# --- Flask ---
SECRET_KEY = "change-this-secret-key"

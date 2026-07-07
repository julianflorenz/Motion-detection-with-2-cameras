# =====================================================================
# Database helper - connection + schedule checking
# =====================================================================
import datetime
import pymysql
import config


def get_conn():
    """Open a new connection to MariaDB."""
    return pymysql.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


# ---------------------------------------------------------------------
# Schedule checking
# ---------------------------------------------------------------------
# Day letters used in the schedule CSV: M T W Th F Sa Su  (e.g. MWF, TTh)
_WEEKDAY_TOKEN = {0: "M", 1: "T", 2: "W", 3: "Th", 4: "F", 5: "Sa", 6: "Su"}


def _parse_days(days_str):
    """Split a days string like 'MWF' or 'TTh' into tokens
    ['M','W','F'] / ['T','Th']."""
    tokens, i = [], 0
    s = days_str.strip()
    while i < len(s):
        if s[i:i + 2] in ("Th", "Sa", "Su"):
            tokens.append(s[i:i + 2])
            i += 2
        else:
            tokens.append(s[i])
            i += 1
    return tokens


def _parse_time_range(time_str):
    """'9:00-10:00' -> (time(9,0), time(10,0))."""
    start_s, end_s = time_str.replace(" ", "").split("-")

    def to_time(t):
        h, m = t.split(":")
        return datetime.time(int(h), int(m))

    return to_time(start_s), to_time(end_s)


def scheduled_class_now(room, when=None):
    """Return the courseCode scheduled in `room` right now, or None."""
    when = when or datetime.datetime.now()
    today = _WEEKDAY_TOKEN[when.weekday()]
    now_t = when.time()

    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT courseCode, days, time FROM course_schedule WHERE room=%s",
                (room,),
            )
            for row in cur.fetchall():
                if today not in _parse_days(row["days"]):
                    continue
                try:
                    start, end = _parse_time_range(row["time"])
                except ValueError:
                    continue  # badly formatted row, skip
                if start <= now_t <= end:
                    return row["courseCode"]
    finally:
        conn.close()
    return None


# ---------------------------------------------------------------------
# Logging helpers
# ---------------------------------------------------------------------
def log_motion(camera, room, event, course_code=None, screenshot=None):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO motion_logs (camera, room, event, courseCode, screenshot, ts) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (camera, room, event, course_code, screenshot,
                 datetime.datetime.now()),
            )
    finally:
        conn.close()


def add_notification(message):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notifications (message, ts) VALUES (%s, %s)",
                (message, datetime.datetime.now()),
            )
    finally:
        conn.close()

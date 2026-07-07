# =====================================================================
# Admin web app
#   - Face-recognition login (primary) + admin ID/password (backup)
#   - Dashboard: notifications, room status, recent motion logs
#   - CSV uploads: students, course schedule, enrolment
#   - View screenshots of unscheduled detections
#
# Run:  python3 app.py     then open  http://<pi-ip>:5000
# =====================================================================
import csv
import io
import os
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, send_from_directory)
from werkzeug.security import check_password_hash

import config
import db
import face_login

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


# ---------------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# ---------------------------- login ----------------------------------
@app.route("/")
def index():
    return redirect(url_for("dashboard" if "admin_id" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":            # backup: ID + password
        admin_id = request.form.get("adminID", "").strip()
        password = request.form.get("password", "")
        conn = db.get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM admins WHERE adminID=%s", (admin_id,))
            admin = cur.fetchone()
        conn.close()
        if admin and check_password_hash(admin["password_hash"], password):
            session["admin_id"] = admin["adminID"]
            session["admin_name"] = admin["name"]
            return redirect(url_for("dashboard"))
        flash("Invalid admin ID or password.")
    return render_template("login.html")


@app.route("/face-login", methods=["POST"])
def face_login_route():
    result, reason = face_login.recognize_admin()
    if result:
        admin_id, name = result
        session["admin_id"] = admin_id
        session["admin_name"] = name
        return redirect(url_for("dashboard"))
    flash(f"Face login failed: {reason} You can use ID login as backup.")
    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# -------------------------- dashboard --------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    conn = db.get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM notifications ORDER BY ts DESC LIMIT 15")
        notifications = cur.fetchall()
        cur.execute("SELECT * FROM motion_logs ORDER BY ts DESC LIMIT 25")
        logs = cur.fetchall()

        # latest status per room
        status = {}
        for cam in config.CAMERAS:
            cur.execute(
                "SELECT event, ts FROM motion_logs WHERE room=%s "
                "AND event IN ('OCCUPIED','VACATED','UNSCHEDULED') "
                "ORDER BY ts DESC LIMIT 1", (cam["room"],))
            row = cur.fetchone()
            if row:
                occupied = row["event"] in ("OCCUPIED", "UNSCHEDULED")
                status[cam["room"]] = ("OCCUPIED" if occupied else "VACANT",
                                       row["ts"])
            else:
                status[cam["room"]] = ("NO DATA", None)
    conn.close()
    return render_template("dashboard.html", notifications=notifications,
                           logs=logs, status=status)


# ------------------------- CSV uploads -------------------------------
UPLOAD_SPECS = {
    "students": {
        "columns": 3,
        "sql": "INSERT INTO students (studentID, lastname, firstname) "
               "VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE "
               "lastname=VALUES(lastname), firstname=VALUES(firstname)",
        "label": "Student information (studentID, lastname, firstname)",
    },
    "schedule": {
        "columns": 4,
        "sql": "INSERT INTO course_schedule (courseCode, days, time, room) "
               "VALUES (%s,%s,%s,%s)",
        "label": "Course-Schedule (courseCode, days, time, room)",
    },
    "enrolment": {
        "columns": 2,
        "sql": "INSERT INTO enrolment (studentID, courseCode) VALUES (%s,%s)",
        "label": "Course-Student Enrol (studentID, courseCode)",
    },
}


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        kind = request.form.get("kind")
        file = request.files.get("file")
        spec = UPLOAD_SPECS.get(kind)

        if not spec or not file or not file.filename.lower().endswith(".csv"):
            flash("Please choose a CSV file and a valid upload type.")
            return redirect(url_for("upload"))

        text = file.read().decode("utf-8-sig", errors="replace")
        reader = csv.reader(io.StringIO(text))
        inserted, skipped = 0, 0

        conn = db.get_conn()
        with conn.cursor() as cur:
            for row in reader:
                row = [c.strip() for c in row if c is not None]
                if len(row) < spec["columns"] or row[0].lower() in (
                        "studentid", "coursecode"):   # skip header rows
                    skipped += 1
                    continue
                try:
                    cur.execute(spec["sql"], row[:spec["columns"]])
                    inserted += 1
                except Exception:
                    skipped += 1
        conn.close()
        flash(f"{spec['label']}: {inserted} rows inserted, {skipped} skipped.")
        return redirect(url_for("upload"))

    return render_template("upload.html", specs=UPLOAD_SPECS)


# ----------------------- logs & screenshots --------------------------
@app.route("/logs")
@login_required
def logs():
    conn = db.get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM motion_logs ORDER BY ts DESC LIMIT 200")
        rows = cur.fetchall()
    conn.close()
    return render_template("logs.html", logs=rows)


@app.route("/screenshots/<path:filename>")
@login_required
def screenshot(filename):
    return send_from_directory(os.path.abspath(config.SCREENSHOT_DIR),
                               filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

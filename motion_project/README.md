# Motion Detection with 2 Cameras — Raspberry Pi 4B (Trixie)

Finals Project #2 — School of Computer Studies

## What it does
- Monitors **2 rooms with 2 cameras** using motion detection (MOG2 background subtraction)
- **Notifies** when users are detected in a room / area
- **Logs the timestamp** when users are detected (OCCUPIED)
- **Logs when there are no users** in the room (VACATED)
- **Saves a screenshot** when motion is detected and **no class is scheduled** (UNSCHEDULED alert)
- Admin web dashboard with **face-recognition login** and **ID/password backup login**
- **CSV uploads** for Students, Course-Schedule, and Enrolment (formats per project spec)
- All data stored in **MariaDB**

---

## 1. Copy the project to the Pi

Copy the whole `motion_project` folder to the Pi, e.g.:

```bash
scp -r motion_project pi@<pi-ip>:/home/pi/
cd /home/pi/motion_project
```

## 2. Install packages (Trixie / Raspberry Pi OS)

Trixie blocks system-wide `pip install` (PEP 668), so install everything from apt — no venv needed:

```bash
sudo apt update
sudo apt install -y python3-opencv python3-numpy python3-flask python3-pymysql
```

> `python3-opencv` on Raspberry Pi OS includes the contrib modules
> (`cv2.face`) needed for LBPH face recognition. Verify with:
> `python3 -c "import cv2; print(cv2.__version__); print(cv2.face)"`
> If `cv2.face` is missing, use a venv instead:
> ```bash
> python3 -m venv --system-site-packages venv
> source venv/bin/activate
> pip install opencv-contrib-python flask pymysql
> ```

## 3. Install and set up MariaDB (from the 13-Step Guide)

```bash
sudo apt install -y mariadb-server
sudo systemctl start mariadb
sudo systemctl enable mariadb
sudo mysql_secure_installation     # root password: scs123 (per class guide)
```

Create the group database and user, then load the schema:

```bash
sudo mysql -u root -p
```
```sql
CREATE DATABASE group1_db;
CREATE USER 'group1'@'localhost' IDENTIFIED BY 'group1';
GRANT ALL PRIVILEGES ON group1_db.* TO 'group1'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```
```bash
mysql -u group1 -p group1_db < schema.sql
```

> If your group uses a different DB name / user / password, edit `config.py`.

## 4. Connect and test the cameras

Plug in the two USB webcams, then:

```bash
ls /dev/video*
python3 test_cameras.py
```

Put the two working indexes into `CAMERAS` in `config.py` and set the
room each camera watches (e.g. IC1001, IC1002).

## 5. Create the admin and enroll their face

```bash
python3 create_admin.py     # sets admin ID + backup password
python3 enroll_face.py      # captures 30 face samples + trains the model
```
(Enrollment opens a camera preview window — run it on the Pi desktop or over VNC.)

## 6. Upload the CSV files

Start the web app:

```bash
python3 app.py
```

Open `http://<pi-ip>:5000` in a browser, log in (face or ID), go to
**Upload CSV**, and upload:

- `students.csv` → `studentID,lastname,firstname`
- `schedule.csv` → `courseCode,days,time,room` (e.g. `11012,MWF,9:00-10:00,IC1001`)
- `enrolment.csv` → `studentID,courseCode` (e.g. `202500001,11012`)

## 7. Run the motion detector

In a second terminal:

```bash
python3 motion_detector.py
```

Leave both running. The dashboard shows room status, notifications,
timestamps, and screenshot links for unscheduled detections.

### Optional: auto-start on boot (systemd)

```bash
sudo tee /etc/systemd/system/motion-detector.service > /dev/null <<'EOF'
[Unit]
Description=Motion Detection Service
After=network.target mariadb.service

[Service]
WorkingDirectory=/home/pi/motion_project
ExecStart=/usr/bin/python3 motion_detector.py
Restart=always
User=pi

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now motion-detector
```
(Do the same for `app.py` if you want the dashboard on boot.)

---

## Tuning

| Setting (config.py) | What it does |
|---|---|
| `MIN_CONTOUR_AREA` | Raise if small movement triggers false alarms |
| `VACANT_AFTER_SECONDS` | How long with no motion before logging VACATED |
| `SCREENSHOT_COOLDOWN` | Min seconds between unscheduled screenshots |
| `LBPH_CONFIDENCE_MAX` | Face login strictness (lower = stricter) |

## File map

```
config.py           all settings (DB, cameras, thresholds)
schema.sql          MariaDB tables
db.py               DB connection + schedule check + logging
motion_detector.py  2-camera motion detection service
test_cameras.py     find working camera indexes
create_admin.py     create admin (ID + password backup)
enroll_face.py      capture face samples + train LBPH model
face_login.py       face recognition used at login
app.py              Flask dashboard / uploads / logs
templates/          web pages
```

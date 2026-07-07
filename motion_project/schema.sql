-- =====================================================================
-- Motion Detection with 2 Cameras - Database Schema
-- Run with:  mysql -u group1 -p group1_db < schema.sql
-- (or as root:  sudo mysql -u root -p group1_db < schema.sql)
-- =====================================================================

-- Student information: studentID, lastname, firstname
CREATE TABLE IF NOT EXISTS students (
    studentID   VARCHAR(20) PRIMARY KEY,
    lastname    VARCHAR(50) NOT NULL,
    firstname   VARCHAR(50) NOT NULL
);

-- Course-Schedule information: courseCode, days, time, room
-- example: 11012, MWF, 9:00-10:00, IC1001
CREATE TABLE IF NOT EXISTS course_schedule (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    courseCode  VARCHAR(20) NOT NULL,
    days        VARCHAR(20) NOT NULL,      -- e.g. MWF, TTh
    time        VARCHAR(20) NOT NULL,      -- e.g. 9:00-10:00
    room        VARCHAR(20) NOT NULL
);

-- Course-Student Enrol: studentID, courseCode
-- example: 202500001, 11012
CREATE TABLE IF NOT EXISTS enrolment (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    studentID   VARCHAR(20) NOT NULL,
    courseCode  VARCHAR(20) NOT NULL
);

-- Admin accounts (ID + password backup login, face_label used by LBPH)
CREATE TABLE IF NOT EXISTS admins (
    adminID     VARCHAR(20) PRIMARY KEY,
    name        VARCHAR(80) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    face_label  INT UNIQUE                 -- numeric label used by the face recognizer
);

-- Motion / occupancy log
-- event: OCCUPIED (users detected), VACATED (no users in the room),
--        UNSCHEDULED (detection while no class is scheduled -> screenshot saved)
CREATE TABLE IF NOT EXISTS motion_logs (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    camera      INT NOT NULL,
    room        VARCHAR(20) NOT NULL,
    event       VARCHAR(20) NOT NULL,
    courseCode  VARCHAR(20),               -- class scheduled at that moment (if any)
    screenshot  VARCHAR(255),              -- path of saved screenshot (UNSCHEDULED only)
    ts          DATETIME NOT NULL
);

-- Notifications shown on the admin dashboard
CREATE TABLE IF NOT EXISTS notifications (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    message     VARCHAR(255) NOT NULL,
    seen        TINYINT DEFAULT 0,
    ts          DATETIME NOT NULL
);

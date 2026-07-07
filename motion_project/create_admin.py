# =====================================================================
# Create an admin account (used for ID + password backup login).
# Run:  python3 create_admin.py
# =====================================================================
from getpass import getpass
from werkzeug.security import generate_password_hash

import db


def main():
    admin_id = input("Admin ID: ").strip()
    name = input("Full name: ").strip()
    password = getpass("Password: ")
    confirm = getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.")
        return

    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            # face_label = next free number, used later by enroll_face.py
            cur.execute("SELECT COALESCE(MAX(face_label), 0) + 1 AS nxt FROM admins")
            label = cur.fetchone()["nxt"]
            cur.execute(
                "INSERT INTO admins (adminID, name, password_hash, face_label) "
                "VALUES (%s, %s, %s, %s)",
                (admin_id, name, generate_password_hash(password), label),
            )
        print(f"Admin '{admin_id}' created (face label {label}).")
        print("Next: run  python3 enroll_face.py  to register their face.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

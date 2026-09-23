"""
Create or reset the admin login for FuelStation.

Usage:
    python create_admin.py <username> <password> ["Full Name"]

Example:
    python create_admin.py admin MyStrongPass123 "Station Manager"
"""
import sys
from werkzeug.security import generate_password_hash
from app import get_db  # reuses the same DB connection settings as the app


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    username = sys.argv[1]
    password = sys.argv[2]
    full_name = sys.argv[3] if len(sys.argv) > 3 else username
    password_hash = generate_password_hash(password)

    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT id FROM admins WHERE username = ?",
            (username,),
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE admins SET password_hash = ?, full_name = ? WHERE username = ?",
                (password_hash, full_name, username),
            )
            print(f"Updated password for existing admin '{username}'.")
        else:
            conn.execute(
                "INSERT INTO admins (username, password_hash, full_name) VALUES (?, ?, ?)",
                (username, password_hash, full_name),
            )
            print(f"Created new admin '{username}'.")

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()

"""
Create or reset the admin login for FuelStation.

Usage:
    python create_admin.py <username> <password> ["Full Name"]

Example:
    python create_admin.py admin MyStrongPass123 "Station Manager"
"""
import sys
from werkzeug.security import generate_password_hash
from app import app, get_db


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    username = sys.argv[1]
    password = sys.argv[2]
    full_name = sys.argv[3] if len(sys.argv) > 3 else username
    password_hash = generate_password_hash(password)

    mysql_backend = app.config["DB_BACKEND"] == "mysql"
    placeholder = "%s" if mysql_backend else "?"

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            f"SELECT admin_id FROM admins WHERE username = {placeholder}",
            (username,),
        )
        existing = cur.fetchone()

        if existing:
            cur.execute(
                f"UPDATE admins SET password_hash = {placeholder}, name = {placeholder} WHERE username = {placeholder}",
                (password_hash, full_name, username),
            )
            print(f"Updated password for existing admin '{username}'.")
        else:
            cur.execute(
                f"INSERT INTO admins (username, password_hash, name) VALUES ({placeholder}, {placeholder}, {placeholder})",
                (username, password_hash, full_name),
            )
            print(f"Created new admin '{username}'.")

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()

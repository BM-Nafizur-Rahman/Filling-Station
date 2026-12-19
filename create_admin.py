"""Create or reset an admin account from the trusted server terminal only."""
import getpass
import re
import sys

from werkzeug.security import generate_password_hash
from app import app, get_db


def main():
    if len(sys.argv) > 2:
        print("Usage: python create_admin.py [username]")
        print("Run without a password argument so it is not saved in terminal history.")
        return 2

    username = (sys.argv[1] if len(sys.argv) == 2 else input("Admin username: ")).strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        print("Username must be 3-50 characters: letters, numbers, dot, underscore or hyphen.")
        return 2

    full_name = input("Admin full name: ").strip() or username
    password = getpass.getpass("New password (at least 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(password) < 12:
        print("Password must be at least 12 characters.")
        return 2
    if password != confirmation:
        print("Passwords do not match.")
        return 2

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
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

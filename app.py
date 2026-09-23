"""
FuelStation — a full-stack filling-station website.

Backend:  Flask (Python)
Database: MySQL (via PyMySQL)

Run locally:
    1. Create the database:   mysql -u root -p < schema.sql
    2. Seed sample data:      mysql -u root -p < seed.sql
    3. pip install -r requirements.txt
    4. python app.py
    5. Visit http://localhost:5000  (site)  and  /admin (dashboard)

See README.md for full setup + default admin credentials.
"""

from functools import wraps
from datetime import datetime
import os
import sqlite3

import pymysql
import pymysql.cursors
from flask import (
    Flask, render_template, request, jsonify,
    session, redirect, url_for, flash
)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config

app = Flask(__name__)
app.config.from_object(Config)


def normalize_sqlite_sql(sql):
    sqlite_sql = sql.strip()
    sqlite_sql = sqlite_sql.replace("%s", "?")
    sqlite_sql = sqlite_sql.replace(
        "ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)",
        "ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value",
    )
    return sqlite_sql


def initialize_sqlite_database():
    if app.config["DB_BACKEND"] != "sqlite":
        return

    os.makedirs(os.path.dirname(app.config["SQLITE_PATH"]) or ".", exist_ok=True)
    conn = sqlite3.connect(app.config["SQLITE_PATH"])
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS site_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS fuel_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fuel_name TEXT NOT NULL,
                price REAL NOT NULL,
                unit TEXT DEFAULT 'Litre',
                display_order INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE UNIQUE INDEX IF NOT EXISTS idx_fuel_prices_name
                ON fuel_prices(fuel_name);

            CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                icon TEXT DEFAULT 'fuel',
                display_order INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS testimonials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                message TEXT NOT NULL,
                rating INTEGER DEFAULT 5,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS gallery (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_url TEXT NOT NULL,
                caption TEXT,
                display_order INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS contact_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                subject TEXT,
                message TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        conn.execute(
            """
            INSERT OR IGNORE INTO site_settings (setting_key, setting_value) VALUES
                ('station_name', 'M/S Milon & Brothers Filling Station'),
                ('tagline', 'Trusted fuel, service, and roadside support since 1986.'),
                ('phone', '01711363692, 01927969636'),
                ('email', 'info@milonbrothersfuel.com'),
                ('address', 'Main Road, Bangladesh'),
                ('open_hours', 'Open daily from 6:00 AM to 10:00 PM'),
                ('accent_color', '#F59E0B'),
                ('secondary_color', '#1E3A8A'),
                ('facebook_url', ''),
                ('map_embed_url', ''),
                ('established_year', '1986')
            """
        )

        conn.execute(
            """
            DELETE FROM fuel_prices
            WHERE id NOT IN (
                SELECT MIN(id)
                FROM fuel_prices
                GROUP BY fuel_name
            )
            """
        )

        conn.execute(
            """
            INSERT OR IGNORE INTO fuel_prices (fuel_name, price, unit, display_order, is_active) VALUES
                ('Octane', 165.60, 'Litre', 1, 1),
                ('Petrol', 160.60, 'Litre', 2, 1),
                ('Diesel', 135.60, 'Litre', 3, 1),
                ('LPG', 73.63, 'Kg', 4, 1)
            """
        )
        conn.commit()
    finally:
        conn.close()


# ----------------------------------------------------------------
# Database helpers
# ----------------------------------------------------------------
def get_db():
    """Open a fresh database connection returning rows as dict-like objects."""
    if app.config["DB_BACKEND"] == "sqlite":
        conn = sqlite3.connect(app.config["SQLITE_PATH"])
        conn.row_factory = sqlite3.Row
        return conn

    return pymysql.connect(
        host=app.config["MYSQL_HOST"],
        port=app.config["MYSQL_PORT"],
        user=app.config["MYSQL_USER"],
        password=app.config["MYSQL_PASSWORD"],
        database=app.config["MYSQL_DB"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def query(sql, params=None, fetch="all"):
    """Run a SQL statement. fetch: 'all' | 'one' | None (for writes)."""
    conn = get_db()
    try:
        with conn:
            cur = conn.cursor()
            sql_to_run = normalize_sqlite_sql(sql) if app.config["DB_BACKEND"] == "sqlite" else sql
            cur.execute(sql_to_run, params or ())
            if fetch == "all":
                return cur.fetchall()
            if fetch == "one":
                return cur.fetchone()
            if sql.strip().upper().startswith("INSERT"):
                return cur.lastrowid
            return cur.rowcount
    finally:
        conn.close()


def get_settings():
    rows = query("SELECT setting_key, setting_value FROM site_settings")
    return {r["setting_key"]: r["setting_value"] for r in rows}


initialize_sqlite_database()


# ----------------------------------------------------------------
# Admin auth helpers
# ----------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            if request.path.startswith("/admin/api/"):
                return jsonify({"error": "unauthorized"}), 401
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


# ==================================================================
# PUBLIC SITE
# ==================================================================
@app.route("/")
def index():
    settings = get_settings()
    fuel_prices = query(
        "SELECT * FROM fuel_prices WHERE is_active = 1 ORDER BY display_order"
    )
    services = query(
        "SELECT * FROM services WHERE is_active = 1 ORDER BY display_order"
    )
    testimonials = query(
        "SELECT * FROM testimonials WHERE is_active = 1 ORDER BY created_at DESC"
    )
    gallery = query(
        "SELECT * FROM gallery WHERE is_active = 1 ORDER BY display_order"
    )
    return render_template(
        "index.html",
        settings=settings,
        fuel_prices=fuel_prices,
        services=services,
        testimonials=testimonials,
        gallery=gallery,
        year=datetime.now().year,
    )


@app.route("/api/contact", methods=["POST"])
def api_contact():
    data = request.get_json(silent=True) or request.form
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()

    if not name or not email or not message:
        return jsonify({"ok": False, "error": "Name, email and message are required."}), 400

    query(
        """INSERT INTO contact_messages (name, email, phone, subject, message)
           VALUES (%s, %s, %s, %s, %s)""",
        (name, email, phone, subject, message),
        fetch=None,
    )
    return jsonify({"ok": True, "message": "Thanks — we'll get back to you shortly."})


# ==================================================================
# ADMIN — AUTH
# ==================================================================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = query("SELECT * FROM admins WHERE username = %s", (username,), fetch="one")
        if admin and check_password_hash(admin["password_hash"], password):
            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["full_name"] or admin["username"]
            return redirect(url_for("admin_dashboard"))
        flash("Invalid username or password.")
    return render_template("admin/login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin")
@login_required
def admin_dashboard():
    return render_template("admin/dashboard.html", admin_name=session.get("admin_name"))


# ==================================================================
# ADMIN — JSON API (fuel prices, services, testimonials, settings, messages)
# All require login. The dashboard's JS calls these with fetch().
# ==================================================================

# ---- Fuel prices -------------------------------------------------
@app.route("/admin/api/fuel-prices", methods=["GET", "POST"])
@login_required
def admin_fuel_prices():
    if request.method == "GET":
        return jsonify(query("SELECT * FROM fuel_prices ORDER BY display_order"))
    d = request.get_json()
    new_id = query(
        """INSERT INTO fuel_prices (fuel_name, price, unit, display_order, is_active)
           VALUES (%s, %s, %s, %s, %s)""",
        (d["fuel_name"], d["price"], d.get("unit", "Litre"), d.get("display_order", 0), 1),
        fetch=None,
    )
    return jsonify({"ok": True, "id": new_id})


@app.route("/admin/api/fuel-prices/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_fuel_price_detail(item_id):
    if request.method == "DELETE":
        query("DELETE FROM fuel_prices WHERE id = %s", (item_id,), fetch=None)
        return jsonify({"ok": True})
    d = request.get_json()
    query(
        """UPDATE fuel_prices SET fuel_name=%s, price=%s, unit=%s,
           display_order=%s, is_active=%s WHERE id=%s""",
        (d["fuel_name"], d["price"], d.get("unit", "Litre"),
         d.get("display_order", 0), int(d.get("is_active", 1)), item_id),
        fetch=None,
    )
    return jsonify({"ok": True})


# ---- Services ------------------------------------------------------
@app.route("/admin/api/services", methods=["GET", "POST"])
@login_required
def admin_services():
    if request.method == "GET":
        return jsonify(query("SELECT * FROM services ORDER BY display_order"))
    d = request.get_json()
    new_id = query(
        """INSERT INTO services (title, description, icon, display_order, is_active)
           VALUES (%s, %s, %s, %s, 1)""",
        (d["title"], d.get("description", ""), d.get("icon", "fuel"), d.get("display_order", 0)),
        fetch=None,
    )
    return jsonify({"ok": True, "id": new_id})


@app.route("/admin/api/services/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_service_detail(item_id):
    if request.method == "DELETE":
        query("DELETE FROM services WHERE id = %s", (item_id,), fetch=None)
        return jsonify({"ok": True})
    d = request.get_json()
    query(
        """UPDATE services SET title=%s, description=%s, icon=%s,
           display_order=%s, is_active=%s WHERE id=%s""",
        (d["title"], d.get("description", ""), d.get("icon", "fuel"),
         d.get("display_order", 0), int(d.get("is_active", 1)), item_id),
        fetch=None,
    )
    return jsonify({"ok": True})


# ---- Testimonials ---------------------------------------------------
@app.route("/admin/api/testimonials", methods=["GET", "POST"])
@login_required
def admin_testimonials():
    if request.method == "GET":
        return jsonify(query("SELECT * FROM testimonials ORDER BY created_at DESC"))
    d = request.get_json()
    new_id = query(
        """INSERT INTO testimonials (customer_name, message, rating, is_active)
           VALUES (%s, %s, %s, 1)""",
        (d["customer_name"], d["message"], d.get("rating", 5)),
        fetch=None,
    )
    return jsonify({"ok": True, "id": new_id})


@app.route("/admin/api/testimonials/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_testimonial_detail(item_id):
    if request.method == "DELETE":
        query("DELETE FROM testimonials WHERE id = %s", (item_id,), fetch=None)
        return jsonify({"ok": True})
    d = request.get_json()
    query(
        """UPDATE testimonials SET customer_name=%s, message=%s, rating=%s,
           is_active=%s WHERE id=%s""",
        (d["customer_name"], d["message"], d.get("rating", 5),
         int(d.get("is_active", 1)), item_id),
        fetch=None,
    )
    return jsonify({"ok": True})


# ---- Site settings (theme colors, station name, contact info...) ---
@app.route("/admin/api/settings", methods=["GET", "POST"])
@login_required
def admin_settings():
    if request.method == "GET":
        return jsonify(get_settings())
    d = request.get_json()
    for key, value in d.items():
        query(
            """INSERT INTO site_settings (setting_key, setting_value) VALUES (%s, %s)
               ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)""",
            (key, value),
            fetch=None,
        )
    return jsonify({"ok": True})


# ---- Contact messages (read-only inbox + mark read/delete) ---------
@app.route("/admin/api/messages", methods=["GET"])
@login_required
def admin_messages():
    return jsonify(query("SELECT * FROM contact_messages ORDER BY created_at DESC"))


@app.route("/admin/api/messages/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_message_detail(item_id):
    if request.method == "DELETE":
        query("DELETE FROM contact_messages WHERE id = %s", (item_id,), fetch=None)
        return jsonify({"ok": True})
    query("UPDATE contact_messages SET is_read = 1 WHERE id = %s", (item_id,), fetch=None)
    return jsonify({"ok": True})


# ---- Change admin password ------------------------------------------
@app.route("/admin/api/change-password", methods=["POST"])
@login_required
def admin_change_password():
    d = request.get_json()
    admin = query("SELECT * FROM admins WHERE id = %s", (session["admin_id"],), fetch="one")
    if not check_password_hash(admin["password_hash"], d.get("current_password", "")):
        return jsonify({"ok": False, "error": "Current password is incorrect."}), 400
    new_hash = generate_password_hash(d["new_password"])
    query("UPDATE admins SET password_hash = %s WHERE id = %s", (new_hash, admin["id"]), fetch=None)
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

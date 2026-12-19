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
                admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                name TEXT,
                phone TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS supplier (
                supp_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT
            );

            CREATE TABLE IF NOT EXISTS fuel_station (
                station_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                address TEXT
            );

            CREATE TABLE IF NOT EXISTS fuel_type (
                type_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                price REAL NOT NULL,
                unit TEXT DEFAULT 'Litre',
                display_order INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS fuel_purchase (
                purch_id INTEGER PRIMARY KEY AUTOINCREMENT,
                liters REAL NOT NULL,
                cost REAL NOT NULL,
                admin_id INTEGER NOT NULL,
                supp_id INTEGER NOT NULL,
                type_id INTEGER NOT NULL,
                purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (admin_id) REFERENCES admins(admin_id),
                FOREIGN KEY (supp_id) REFERENCES supplier(supp_id),
                FOREIGN KEY (type_id) REFERENCES fuel_type(type_id)
            );

            CREATE TABLE IF NOT EXISTS employee (
                emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                job_role TEXT,
                admin_id INTEGER,
                station_id INTEGER,
                FOREIGN KEY (admin_id) REFERENCES admins(admin_id),
                FOREIGN KEY (station_id) REFERENCES fuel_station(station_id)
            );

            CREATE TABLE IF NOT EXISTS customer (
                cust_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT
            );

            CREATE TABLE IF NOT EXISTS user_account (
                acct_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role TEXT NOT NULL,
                admin_id INTEGER,
                cust_id INTEGER,
                FOREIGN KEY (admin_id) REFERENCES admins(admin_id),
                FOREIGN KEY (cust_id) REFERENCES customer(cust_id)
            );

            CREATE TABLE IF NOT EXISTS login_session (
                session_no INTEGER PRIMARY KEY AUTOINCREMENT,
                login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                acct_id INTEGER,
                FOREIGN KEY (acct_id) REFERENCES user_account(acct_id)
            );

            CREATE TABLE IF NOT EXISTS fuel_tank (
                tank_id INTEGER PRIMARY KEY AUTOINCREMENT,
                capacity REAL NOT NULL,
                level REAL NOT NULL DEFAULT 0,
                station_id INTEGER,
                type_id INTEGER,
                FOREIGN KEY (station_id) REFERENCES fuel_station(station_id),
                FOREIGN KEY (type_id) REFERENCES fuel_type(type_id)
            );

            CREATE TABLE IF NOT EXISTS pump (
                pump_no INTEGER PRIMARY KEY,
                tank_id INTEGER,
                status TEXT DEFAULT 'active',
                model TEXT,
                FOREIGN KEY (tank_id) REFERENCES fuel_tank(tank_id)
            );

            CREATE TABLE IF NOT EXISTS vehicle (
                veh_id INTEGER PRIMARY KEY AUTOINCREMENT,
                plate_no TEXT NOT NULL UNIQUE,
                type TEXT,
                cust_id INTEGER,
                FOREIGN KEY (cust_id) REFERENCES customer(cust_id)
            );

            CREATE TABLE IF NOT EXISTS fuel_sale (
                sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                liters REAL NOT NULL,
                sale_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                cust_id INTEGER,
                emp_id INTEGER,
                tank_id INTEGER,
                pump_no INTEGER,
                FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
                FOREIGN KEY (emp_id) REFERENCES employee(emp_id),
                FOREIGN KEY (tank_id) REFERENCES fuel_tank(tank_id),
                FOREIGN KEY (pump_no) REFERENCES pump(pump_no)
            );

            CREATE TABLE IF NOT EXISTS payment (
                pay_id INTEGER PRIMARY KEY AUTOINCREMENT,
                method TEXT NOT NULL,
                amount REAL NOT NULL,
                paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                sale_id INTEGER,
                FOREIGN KEY (sale_id) REFERENCES fuel_sale(sale_id)
            );

            CREATE TABLE IF NOT EXISTS invoice (
                sale_id INTEGER NOT NULL,
                inv_no TEXT NOT NULL,
                inv_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total REAL NOT NULL,
                PRIMARY KEY (sale_id, inv_no),
                FOREIGN KEY (sale_id) REFERENCES fuel_sale(sale_id)
            );

            CREATE TABLE IF NOT EXISTS feedback (
                fb_id INTEGER PRIMARY KEY AUTOINCREMENT,
                rating INTEGER NOT NULL,
                comment TEXT,
                cust_id INTEGER,
                FOREIGN KEY (cust_id) REFERENCES customer(cust_id)
            );

            CREATE TABLE IF NOT EXISTS site_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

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

        admin_columns = {row[1] for row in conn.execute("PRAGMA table_info(admins)")}
        if "id" in admin_columns and "admin_id" not in admin_columns:
            conn.execute("ALTER TABLE admins RENAME COLUMN id TO admin_id")
        admin_columns = {row[1] for row in conn.execute("PRAGMA table_info(admins)")}
        if "full_name" in admin_columns and "name" not in admin_columns:
            conn.execute("ALTER TABLE admins RENAME COLUMN full_name TO name")

        legacy_fuels = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='fuel_prices'"
        ).fetchone()
        if legacy_fuels:
            conn.execute(
                """INSERT OR IGNORE INTO fuel_type
                   (name, price, unit, display_order, is_active, updated_at)
                   SELECT fuel_name, price, unit, display_order, is_active, updated_at
                   FROM fuel_prices"""
            )
            conn.execute("DROP TABLE fuel_prices")

        conn.execute(
            """
            INSERT OR IGNORE INTO site_settings (setting_key, setting_value) VALUES
                ('station_name', 'M/S Milon & Brothers'),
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
            "UPDATE site_settings SET setting_value = ? WHERE setting_key = 'station_name' AND setting_value = ?",
            ('M/S Milon & Brothers', 'M/S Milon & Brothers Filling Station')
        )

        conn.execute(
            """
            DELETE FROM fuel_type
            WHERE type_id NOT IN (
                SELECT MIN(type_id)
                FROM fuel_type
                GROUP BY name
            )
            """
        )

        conn.execute(
            """
            INSERT OR IGNORE INTO fuel_type (name, price, unit, display_order, is_active) VALUES
                ('Octane', 165.60, 'Litre', 1, 1),
                ('Petrol', 160.60, 'Litre', 2, 1),
                ('Diesel', 135.60, 'Litre', 3, 1),
                ('LPG', 73.63, 'Kg', 4, 1)
            """
        )
        conn.execute(
            """INSERT INTO fuel_station (name, address)
                SELECT 'Main Filling Station', 'Main Road, Bangladesh'
                WHERE NOT EXISTS (SELECT 1 FROM fuel_station WHERE name='Main Filling Station')"""
        )
        conn.execute(
            """INSERT INTO customer (name, phone)
                SELECT 'Rafiq Hasan', '01710000001'
                WHERE NOT EXISTS (SELECT 1 FROM customer WHERE name='Rafiq Hasan')"""
        )
        conn.execute(
            """INSERT INTO customer (name, phone)
                SELECT 'Nusrat Jahan', '01710000002'
                WHERE NOT EXISTS (SELECT 1 FROM customer WHERE name='Nusrat Jahan')"""
        )
        conn.execute(
            """INSERT INTO employee (name, job_role, station_id)
                SELECT 'Karim Ahmed', 'Pump Attendant', station_id
                FROM fuel_station WHERE name='Main Filling Station'
                AND NOT EXISTS (SELECT 1 FROM employee WHERE name='Karim Ahmed')"""
        )
        conn.execute(
            """INSERT INTO employee (name, job_role, station_id)
                SELECT 'Salma Khatun', 'Cashier', station_id
                FROM fuel_station WHERE name='Main Filling Station'
                AND NOT EXISTS (SELECT 1 FROM employee WHERE name='Salma Khatun')"""
        )
        conn.execute(
            """INSERT INTO fuel_tank (capacity, level, station_id, type_id)
                SELECT 10000, 6500, fs.station_id, ft.type_id
                FROM fuel_station fs CROSS JOIN fuel_type ft
                WHERE fs.name='Main Filling Station' AND ft.name='Octane'
                AND NOT EXISTS (SELECT 1 FROM fuel_tank WHERE type_id=ft.type_id)"""
        )
        conn.execute(
            """INSERT INTO fuel_tank (capacity, level, station_id, type_id)
                SELECT 12000, 8000, fs.station_id, ft.type_id
                FROM fuel_station fs CROSS JOIN fuel_type ft
                WHERE fs.name='Main Filling Station' AND ft.name='Diesel'
                AND NOT EXISTS (SELECT 1 FROM fuel_tank WHERE type_id=ft.type_id)"""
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
        cur = conn.cursor()
        sql_to_run = normalize_sqlite_sql(sql) if app.config["DB_BACKEND"] == "sqlite" else sql
        cur.execute(sql_to_run, params or ())

        if app.config["DB_BACKEND"] == "sqlite":
            conn.commit()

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
        """SELECT type_id AS id, name AS fuel_name, price, unit,
                  display_order, is_active, updated_at
           FROM fuel_type WHERE is_active = 1 ORDER BY display_order"""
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
            session["admin_id"] = admin["admin_id"]
            session["admin_name"] = admin["name"] or admin["username"]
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
        return jsonify(query("""SELECT type_id AS id, name AS fuel_name, price, unit,
                               display_order, is_active, updated_at
                                FROM fuel_type ORDER BY display_order"""))
    d = request.get_json()
    new_id = query(
        """INSERT INTO fuel_type (name, price, unit, display_order, is_active)
           VALUES (%s, %s, %s, %s, %s)""",
        (d["fuel_name"], d["price"], d.get("unit", "Litre"), d.get("display_order", 0), 1),
        fetch=None,
    )
    return jsonify({"ok": True, "id": new_id})


@app.route("/admin/api/fuel-prices/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_fuel_price_detail(item_id):
    if request.method == "DELETE":
        query("DELETE FROM fuel_type WHERE type_id = %s", (item_id,), fetch=None)
        return jsonify({"ok": True})
    d = request.get_json()
    query(
        """UPDATE fuel_type SET name=%s, price=%s, unit=%s,
           display_order=%s, is_active=%s WHERE type_id=%s""",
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
    admin = query("SELECT * FROM admins WHERE admin_id = %s", (session["admin_id"],), fetch="one")
    if not check_password_hash(admin["password_hash"], d.get("current_password", "")):
        return jsonify({"ok": False, "error": "Current password is incorrect."}), 400
    new_hash = generate_password_hash(d["new_password"])
    query("UPDATE admins SET password_hash = %s WHERE admin_id = %s", (new_hash, admin["admin_id"]), fetch=None)
    return jsonify({"ok": True})


# ---- Customers ----------------------------------------------------
@app.route("/admin/api/customers", methods=["GET", "POST"])
@login_required
def admin_customers():
    if request.method == "GET":
        return jsonify(query("""SELECT c.cust_id, c.name, c.phone,
                                       COUNT(v.veh_id) AS vehicle_count
                                FROM customer c
                                LEFT JOIN vehicle v ON v.cust_id = c.cust_id
                                GROUP BY c.cust_id, c.name, c.phone
                                ORDER BY c.name"""))

    d = request.get_json(silent=True) or {}
    name = (d.get("name") or "").strip()
    phone = (d.get("phone") or "").strip()
    if not name:
        return jsonify({"ok": False, "error": "Customer name is required."}), 400

    new_id = query(
        "INSERT INTO customer (name, phone) VALUES (%s, %s)",
        (name, phone), fetch=None,
    )
    return jsonify({"ok": True, "id": new_id})


@app.route("/admin/api/customers/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_customer_detail(item_id):
    if request.method == "DELETE":
        query("DELETE FROM customer WHERE cust_id = %s", (item_id,), fetch=None)
        return jsonify({"ok": True})

    d = request.get_json(silent=True) or {}
    name = (d.get("name") or "").strip()
    if not name:
        return jsonify({"ok": False, "error": "Customer name is required."}), 400
    query("UPDATE customer SET name=%s, phone=%s WHERE cust_id=%s",
          (name, (d.get("phone") or "").strip(), item_id), fetch=None)
    return jsonify({"ok": True})


# ---- Fuel stock ---------------------------------------------------
@app.route("/admin/api/fuel-stock", methods=["GET", "POST"])
@login_required
def admin_fuel_stock():
    if request.method == "GET":
        return jsonify(query("""SELECT t.tank_id, t.capacity, t.level,
                                       ft.type_id, ft.name AS fuel_name, ft.price,
                                       ft.unit, fs.name AS station_name,
                                       ROUND((t.level * 100.0 / NULLIF(t.capacity, 0)), 1) AS percentage
                                FROM fuel_tank t
                                LEFT JOIN fuel_type ft ON ft.type_id = t.type_id
                                LEFT JOIN fuel_station fs ON fs.station_id = t.station_id
                                ORDER BY t.tank_id"""))

    d = request.get_json(silent=True) or {}
    tank_id = d.get("tank_id")
    type_id = d.get("type_id")
    if tank_id:
        query("UPDATE fuel_tank SET capacity=%s, level=%s, type_id=%s WHERE tank_id=%s",
              (d.get("capacity", 0), d.get("level", 0), type_id or None, tank_id), fetch=None)
        return jsonify({"ok": True})

    new_id = query(
        "INSERT INTO fuel_tank (capacity, level, station_id, type_id) VALUES (%s, %s, %s, %s)",
        (d.get("capacity", 0), d.get("level", 0), d.get("station_id") or None,
         type_id or None), fetch=None,
    )
    return jsonify({"ok": True, "id": new_id})


# ---- Staff and admins ---------------------------------------------
@app.route("/admin/api/staff", methods=["GET", "POST"])
@login_required
def admin_staff():
    if request.method == "GET":
        employees = query("""SELECT e.emp_id, e.name, e.job_role,
                                   e.admin_id, e.station_id,
                                   fs.name AS station_name
                            FROM employee e
                            LEFT JOIN fuel_station fs ON fs.station_id = e.station_id
                            ORDER BY e.name""")
        admins = query("SELECT admin_id, username, name, phone, created_at FROM admins ORDER BY name")
        return jsonify({"employees": employees, "admins": admins})

    d = request.get_json(silent=True) or {}
    name = (d.get("name") or "").strip()
    if not name:
        return jsonify({"ok": False, "error": "Employee name is required."}), 400

    new_id = query(
        "INSERT INTO employee (name, job_role, admin_id, station_id) VALUES (%s, %s, %s, %s)",
        (name, d.get("job_role") or "", d.get("admin_id") or None,
         d.get("station_id") or None), fetch=None,
    )
    return jsonify({"ok": True, "id": new_id})


@app.route("/admin/api/staff/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_staff_detail(item_id):
    if request.method == "DELETE":
        query("DELETE FROM employee WHERE emp_id = %s", (item_id,), fetch=None)
        return jsonify({"ok": True})

    d = request.get_json(silent=True) or {}
    name = (d.get("name") or "").strip()
    if not name:
        return jsonify({"ok": False, "error": "Employee name is required."}), 400
    query("UPDATE employee SET name=%s, job_role=%s, admin_id=%s, station_id=%s WHERE emp_id=%s",
          (name, d.get("job_role") or "", d.get("admin_id") or None,
           d.get("station_id") or None, item_id), fetch=None)
    return jsonify({"ok": True})


# ==================================================================
# PUBLIC API
# ==================================================================
@app.route("/api/live-fuels")
def api_live_fuels():
    fuels = query("""SELECT type_id AS id, name AS fuel_name, price, unit,
                              display_order, is_active
                       FROM fuel_type
                       WHERE is_active = 1
                       ORDER BY display_order""")
    stock = query("""SELECT ft.name AS fuel_name, ft.price, ft.unit,
                            COALESCE(SUM(t.level), 0) AS level,
                            COALESCE(SUM(t.capacity), 0) AS capacity
                     FROM fuel_type ft
                     LEFT JOIN fuel_tank t ON t.type_id = ft.type_id
                     WHERE ft.is_active = 1
                     GROUP BY ft.type_id, ft.name, ft.price, ft.unit
                     ORDER BY ft.display_order""")
    return jsonify({"fuels": fuels, "stock": stock})


@app.route("/api/customer/register", methods=["POST"])
def api_customer_register():
    d = request.get_json(silent=True) or request.form
    name = (d.get("name") or "").strip()
    username = (d.get("username") or "").strip().lower()
    password = d.get("password") or ""
    phone = (d.get("phone") or "").strip()

    if not name or not username or len(password) < 6:
        return jsonify({"ok": False, "error": "Name, username and a 6-character password are required."}), 400

    existing = query("SELECT acct_id FROM user_account WHERE username = %s", (username,), fetch="one")
    if existing:
        return jsonify({"ok": False, "error": "This username is already registered."}), 409

    customer = query("INSERT INTO customer (name, phone) VALUES (%s, %s)", (name, phone), fetch=None)
    acct_id = query(
        "INSERT INTO user_account (username, password, role, cust_id) VALUES (%s, %s, 'customer', %s)",
        (username, generate_password_hash(password), customer), fetch=None,
    )
    query("INSERT INTO login_session (acct_id) VALUES (%s)", (acct_id,), fetch=None)
    session["customer_id"] = customer
    session["customer_name"] = name
    session["customer_username"] = username
    return jsonify({"ok": True, "name": name, "username": username})


@app.route("/api/customer/login", methods=["POST"])
def api_customer_login():
    d = request.get_json(silent=True) or request.form
    username = (d.get("username") or "").strip().lower()
    password = d.get("password") or ""

    account = query("SELECT * FROM user_account WHERE username = %s AND role = 'customer'", (username,), fetch="one")
    if not account or not check_password_hash(account["password"], password):
        return jsonify({"ok": False, "error": "Invalid customer username or password."}), 401

    customer = query("SELECT * FROM customer WHERE cust_id = %s", (account["cust_id"],), fetch="one")
    query("INSERT INTO login_session (acct_id) VALUES (%s)", (account["acct_id"],), fetch=None)
    session["customer_id"] = account["cust_id"]
    session["customer_name"] = customer["name"] if customer else username
    session["customer_username"] = username
    return jsonify({"ok": True, "name": session["customer_name"], "username": username})


@app.route("/api/customer/logout", methods=["POST"])
def api_customer_logout():
    for key in ("customer_id", "customer_name", "customer_username"):
        session.pop(key, None)
    return jsonify({"ok": True})


@app.route("/api/customer/me")
def api_customer_me():
    if not session.get("customer_id"):
        return jsonify({"logged_in": False})
    return jsonify({
        "logged_in": True,
        "name": session.get("customer_name"),
        "username": session.get("customer_username"),
    })


@app.route("/api/feedback", methods=["POST"])
def api_feedback():
    d = request.get_json(silent=True) or request.form
    rating = int(d.get("rating") or 5)
    comment = (d.get("comment") or "").strip()
    rating = max(1, min(5, rating))
    cust_id = session.get("customer_id")

    if not comment:
        return jsonify({"ok": False, "error": "Please enter a feedback comment."}), 400

    query(
        "INSERT INTO feedback (rating, comment, cust_id) VALUES (%s, %s, %s)",
        (rating, comment, cust_id), fetch=None,
    )
    return jsonify({"ok": True, "message": "Thank you — your feedback has been submitted."})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

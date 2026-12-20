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
from decimal import Decimal, InvalidOperation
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
DELIVERY_AREA = "Benapole Municipality"


def normalize_sqlite_sql(sql):
    sqlite_sql = sql.strip()
    sqlite_sql = sqlite_sql.replace("%s", "?")
    sqlite_sql = sqlite_sql.replace(
        "ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)",
        "ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value",
    )
    return sqlite_sql


def execute_sql(cursor, sql, params=None):
    sql_to_run = normalize_sqlite_sql(sql) if app.config["DB_BACKEND"] == "sqlite" else sql
    return cursor.execute(sql_to_run, params or ())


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

            CREATE TABLE IF NOT EXISTS delivery_orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                cust_id INTEGER NOT NULL,
                type_id INTEGER NOT NULL,
                vehicle_id INTEGER,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                unit_price REAL NOT NULL,
                total_amount REAL NOT NULL,
                delivery_area TEXT NOT NULL,
                delivery_address TEXT NOT NULL,
                delivery_phone TEXT NOT NULL,
                payment_method TEXT NOT NULL DEFAULT 'Cash on delivery',
                status TEXT NOT NULL DEFAULT 'confirmed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
                FOREIGN KEY (type_id) REFERENCES fuel_type(type_id),
                FOREIGN KEY (vehicle_id) REFERENCES vehicle(veh_id)
            );

            CREATE TABLE IF NOT EXISTS delivery_order_stock (
                allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                tank_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES delivery_orders(order_id),
                FOREIGN KEY (tank_id) REFERENCES fuel_tank(tank_id)
            );

            CREATE TABLE IF NOT EXISTS customer_reviews (
                review_id INTEGER PRIMARY KEY AUTOINCREMENT,
                cust_id INTEGER NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT NOT NULL,
                is_approved INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (cust_id) REFERENCES customer(cust_id)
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
                ('address', 'Talshari, Benapole, Jashore'),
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
                SELECT 'Main Filling Station', 'Talshari, Benapole, Jashore'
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
        execute_sql(cur, sql, params)

        if app.config["DB_BACKEND"] == "sqlite":
            conn.commit()

        if fetch == "all":
            return [dict(row) for row in cur.fetchall()]
        if fetch == "one":
            row = cur.fetchone()
            return dict(row) if row is not None else None
        if sql.strip().upper().startswith("INSERT"):
            return cur.lastrowid
        return cur.rowcount
    finally:
        conn.close()


def get_settings():
    rows = query("SELECT setting_key, setting_value FROM site_settings")
    return {r["setting_key"]: r["setting_value"] for r in rows}


initialize_sqlite_database()


def initialize_customer_feature_tables():
    if app.config["DB_BACKEND"] != "mysql":
        return

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """CREATE TABLE IF NOT EXISTS delivery_orders (
                order_id INT AUTO_INCREMENT PRIMARY KEY,
                cust_id INT NOT NULL,
                type_id INT NOT NULL,
                vehicle_id INT NULL,
                quantity DECIMAL(12,2) NOT NULL,
                unit VARCHAR(20) NOT NULL,
                unit_price DECIMAL(10,2) NOT NULL,
                total_amount DECIMAL(12,2) NOT NULL,
                delivery_area VARCHAR(100) NOT NULL,
                delivery_address VARCHAR(255) NOT NULL,
                delivery_phone VARCHAR(30) NOT NULL,
                payment_method VARCHAR(30) NOT NULL DEFAULT 'Cash on delivery',
                status VARCHAR(30) NOT NULL DEFAULT 'confirmed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_delivery_order_customer FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
                CONSTRAINT fk_delivery_order_fuel FOREIGN KEY (type_id) REFERENCES fuel_type(type_id),
                CONSTRAINT fk_delivery_order_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicle(veh_id)
            ) ENGINE=InnoDB"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS delivery_order_stock (
                allocation_id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                tank_id INT NOT NULL,
                quantity DECIMAL(12,2) NOT NULL,
                CONSTRAINT fk_delivery_stock_order FOREIGN KEY (order_id) REFERENCES delivery_orders(order_id),
                CONSTRAINT fk_delivery_stock_tank FOREIGN KEY (tank_id) REFERENCES fuel_tank(tank_id)
            ) ENGINE=InnoDB"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS customer_reviews (
                review_id INT AUTO_INCREMENT PRIMARY KEY,
                cust_id INT NOT NULL,
                rating TINYINT NOT NULL,
                comment TEXT NOT NULL,
                is_approved TINYINT(1) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_customer_review_customer FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
                CONSTRAINT chk_customer_review_rating CHECK (rating BETWEEN 1 AND 5)
            ) ENGINE=InnoDB"""
        )
    finally:
        conn.close()


initialize_customer_feature_tables()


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


def customer_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("customer_id"):
            return jsonify({"error": "customer login required"}), 401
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
    customer_reviews = query(
        """SELECT r.review_id AS id, c.name AS customer_name, r.comment AS message,
                  r.rating, r.created_at
           FROM customer_reviews r
           JOIN customer c ON c.cust_id = r.cust_id
           WHERE r.is_approved = 1
           ORDER BY r.created_at DESC"""
    )
    testimonials.extend(customer_reviews)
    testimonials.sort(key=lambda review: str(review["created_at"]), reverse=True)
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


# ---- Customer delivery orders and reviews -------------------------
@app.route("/admin/api/delivery-orders")
@login_required
def admin_delivery_orders():
    return jsonify(query(
        """SELECT o.order_id, o.quantity, o.unit, o.unit_price, o.total_amount,
                  o.delivery_area, o.delivery_address, o.delivery_phone,
                  o.payment_method, o.status, o.created_at, c.name AS customer_name,
                  f.name AS fuel_name
           FROM delivery_orders o
           JOIN customer c ON c.cust_id = o.cust_id
           JOIN fuel_type f ON f.type_id = o.type_id
           ORDER BY o.created_at DESC"""
    ))


@app.route("/admin/api/delivery-orders/<int:order_id>", methods=["PUT"])
@login_required
def admin_delivery_order_detail(order_id):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").strip().lower()
    allowed_statuses = {
        "confirmed", "preparing", "out for delivery", "delivered", "cancelled"
    }
    if status not in allowed_statuses:
        return jsonify({"ok": False, "error": "Select a valid order status."}), 400

    conn = get_db()
    try:
        cur = conn.cursor()
        if app.config["DB_BACKEND"] == "mysql":
            conn.begin()
            execute_sql(cur, "SELECT status, cust_id FROM delivery_orders WHERE order_id = %s FOR UPDATE", (order_id,))
        else:
            cur.execute("BEGIN IMMEDIATE")
            execute_sql(cur, "SELECT status, cust_id FROM delivery_orders WHERE order_id = %s", (order_id,))
        order = cur.fetchone()
        if not order:
            conn.rollback()
            return jsonify({"ok": False, "error": "Order not found."}), 404

        current_status = order["status"]
        if current_status in ("cancelled", "delivered"):
            conn.rollback()
            return jsonify({"ok": False, "error": "This order is already closed."}), 409

        if status in ("cancelled", "delivered"):
            execute_sql(
                cur,
                "SELECT tank_id, quantity FROM delivery_order_stock WHERE order_id = %s",
                (order_id,),
            )
            for allocation in cur.fetchall():
                if status == "cancelled":
                    execute_sql(
                        cur,
                        "UPDATE fuel_tank SET level = level + %s WHERE tank_id = %s",
                        (allocation["quantity"], allocation["tank_id"]),
                    )
                else:
                    execute_sql(
                        cur,
                        "INSERT INTO fuel_sale (liters, cust_id, tank_id) VALUES (%s, %s, %s)",
                        (allocation["quantity"], order["cust_id"], allocation["tank_id"]),
                    )
        execute_sql(
            cur,
            "UPDATE delivery_orders SET status = %s WHERE order_id = %s",
            (status, order_id),
        )
        conn.commit()
        return jsonify({"ok": True})
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@app.route("/admin/api/customer-reviews")
@login_required
def admin_customer_reviews():
    return jsonify(query(
        """SELECT r.review_id, r.rating, r.comment, r.is_approved, r.created_at,
                  c.name AS customer_name
           FROM customer_reviews r
           JOIN customer c ON c.cust_id = r.cust_id
           ORDER BY r.is_approved, r.created_at DESC"""
    ))


@app.route("/admin/api/customer-reviews/<int:review_id>", methods=["PUT"])
@login_required
def admin_customer_review_detail(review_id):
    data = request.get_json(silent=True) or {}
    is_approved = data.get("is_approved")
    if is_approved not in (True, False, 0, 1):
        return jsonify({"ok": False, "error": "Review approval must be true or false."}), 400
    changed = query(
        "UPDATE customer_reviews SET is_approved = %s WHERE review_id = %s",
        (int(bool(is_approved)), review_id),
        fetch=None,
    )
    if changed == 0:
        exists = query("SELECT review_id FROM customer_reviews WHERE review_id = %s", (review_id,), fetch="one")
        if not exists:
            return jsonify({"ok": False, "error": "Review not found."}), 404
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
    return jsonify({"fuels": fuels})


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


@app.route("/api/customer/profile", methods=["GET", "PUT"])
@customer_login_required
def api_customer_profile():
    customer_id = session["customer_id"]
    if request.method == "GET":
        profile = query(
            """SELECT c.cust_id, c.name, c.phone, ua.username
               FROM customer c JOIN user_account ua ON ua.cust_id = c.cust_id
               WHERE c.cust_id = %s AND ua.role = 'customer'""",
            (customer_id,),
            fetch="one",
        )
        if not profile:
            return jsonify({"error": "Customer profile not found."}), 404
        return jsonify(profile)

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    if not name or len(name) > 100 or len(phone) > 30:
        return jsonify({"ok": False, "error": "Enter a name (up to 100 characters) and phone (up to 30 characters)."}), 400
    query("UPDATE customer SET name = %s, phone = %s WHERE cust_id = %s",
          (name, phone, customer_id), fetch=None)
    session["customer_name"] = name
    return jsonify({"ok": True, "name": name})


@app.route("/api/customer/password", methods=["PUT"])
@customer_login_required
def api_customer_password():
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""

    if not all(isinstance(value, str) for value in (current_password, new_password, confirm_password)):
        return jsonify({"ok": False, "error": "Password fields must be text."}), 400
    if not current_password or len(new_password) < 6:
        return jsonify({"ok": False, "error": "Enter your current password and a new password with at least 6 characters."}), 400
    if new_password != confirm_password:
        return jsonify({"ok": False, "error": "New password and confirmation do not match."}), 400

    account = query(
        """SELECT acct_id, password FROM user_account
           WHERE cust_id = %s AND role = 'customer'""",
        (session["customer_id"],),
        fetch="one",
    )
    if not account:
        return jsonify({"ok": False, "error": "Customer account not found."}), 404
    if not check_password_hash(account["password"], current_password):
        return jsonify({"ok": False, "error": "Current password is incorrect."}), 400

    query(
        "UPDATE user_account SET password = %s WHERE acct_id = %s AND role = 'customer'",
        (generate_password_hash(new_password), account["acct_id"]),
        fetch=None,
    )
    return jsonify({"ok": True, "message": "Password changed successfully."})


@app.route("/api/customer/vehicles", methods=["GET", "POST"])
@customer_login_required
def api_customer_vehicles():
    customer_id = session["customer_id"]
    if request.method == "GET":
        return jsonify(query(
            """SELECT veh_id, plate_no, type AS model
               FROM vehicle WHERE cust_id = %s ORDER BY veh_id""",
            (customer_id,),
        ))

    data = request.get_json(silent=True) or {}
    plate_no = (data.get("plate_no") or "").strip()
    model = (data.get("model") or "").strip()
    if not plate_no or len(plate_no) > 30 or not model or len(model) > 50:
        return jsonify({"ok": False, "error": "Vehicle plate and model are required."}), 400
    try:
        vehicle_id = query(
            "INSERT INTO vehicle (plate_no, type, cust_id) VALUES (%s, %s, %s)",
            (plate_no, model, customer_id),
            fetch=None,
        )
    except (pymysql.err.IntegrityError, sqlite3.IntegrityError):
        return jsonify({"ok": False, "error": "This vehicle plate is already registered."}), 409
    return jsonify({"ok": True, "veh_id": vehicle_id})


@app.route("/api/customer/history")
@customer_login_required
def api_customer_history():
    start_date = request.args.get("start", "").strip()
    end_date = request.args.get("end", "").strip()
    for label, value in (("Start", start_date), ("End", end_date)):
        if value:
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError:
                return jsonify({"error": f"{label} date must use YYYY-MM-DD format."}), 400
    if start_date and end_date and start_date > end_date:
        return jsonify({"error": "Start date must be on or before end date."}), 400

    customer_id = session["customer_id"]
    lifetime = query(
        """SELECT COALESCE(ft.name, 'Fuel') AS fuel_name,
                  COALESCE(ft.unit, 'Litre') AS unit,
                  COALESCE(SUM(s.liters), 0) AS total_quantity
           FROM fuel_sale s
           LEFT JOIN fuel_tank t ON t.tank_id = s.tank_id
           LEFT JOIN fuel_type ft ON ft.type_id = t.type_id
           WHERE s.cust_id = %s
           GROUP BY ft.name, ft.unit
           ORDER BY ft.name""",
        (customer_id,),
    )
    purchase_count = query(
        "SELECT COUNT(*) AS purchase_count FROM fuel_sale WHERE cust_id = %s",
        (customer_id,),
        fetch="one",
    )
    filters = ["s.cust_id = %s"]
    params = [customer_id]
    if start_date:
        filters.append("DATE(s.sale_time) >= %s")
        params.append(start_date)
    if end_date:
        filters.append("DATE(s.sale_time) <= %s")
        params.append(end_date)
    where_clause = " AND ".join(filters)
    sales = query(
        f"""SELECT s.sale_id, s.sale_time, s.liters,
                   COALESCE(ft.name, 'Fuel') AS fuel_name,
                   COALESCE(ft.unit, 'Litre') AS unit
            FROM fuel_sale s
            LEFT JOIN fuel_tank t ON t.tank_id = s.tank_id
            LEFT JOIN fuel_type ft ON ft.type_id = t.type_id
            WHERE {where_clause}
            ORDER BY s.sale_time DESC, s.sale_id DESC""",
        tuple(params),
    )
    daily = query(
        f"""SELECT DATE(s.sale_time) AS sale_date,
                   COALESCE(ft.name, 'Fuel') AS fuel_name,
                   COALESCE(ft.unit, 'Litre') AS unit,
                   COALESCE(SUM(s.liters), 0) AS total_quantity,
                   COUNT(*) AS purchase_count
            FROM fuel_sale s
            LEFT JOIN fuel_tank t ON t.tank_id = s.tank_id
            LEFT JOIN fuel_type ft ON ft.type_id = t.type_id
            WHERE {where_clause}
            GROUP BY DATE(s.sale_time), ft.name, ft.unit
            ORDER BY DATE(s.sale_time) DESC, ft.name""",
        tuple(params),
    )
    return jsonify({"purchase_count": purchase_count["purchase_count"],
                    "lifetime_fuels": lifetime, "daily": daily, "sales": sales})


@app.route("/api/customer/orders", methods=["GET", "POST"])
@customer_login_required
def api_customer_orders():
    customer_id = session["customer_id"]
    if request.method == "GET":
        return jsonify(query(
            """SELECT o.order_id, o.quantity, o.unit, o.unit_price, o.total_amount,
                      o.delivery_area, o.delivery_address, o.delivery_phone,
                      o.payment_method, o.status, o.created_at, f.name AS fuel_name
               FROM delivery_orders o
               JOIN fuel_type f ON f.type_id = o.type_id
               WHERE o.cust_id = %s
               ORDER BY o.created_at DESC""",
            (customer_id,),
        ))

    data = request.get_json(silent=True) or {}
    try:
        type_id = int(data.get("type_id"))
        quantity = Decimal(str(data.get("quantity")))
        vehicle_id = int(data["vehicle_id"]) if data.get("vehicle_id") else None
    except (TypeError, ValueError, InvalidOperation):
        return jsonify({"ok": False, "error": "Select a fuel type and enter a valid quantity."}), 400
    address = (data.get("delivery_address") or "").strip()
    phone = (data.get("delivery_phone") or "").strip()
    delivery_area = (data.get("delivery_area") or "").strip()
    if not quantity.is_finite() or quantity <= 0 or quantity > Decimal("10000"):
        return jsonify({"ok": False, "error": "Quantity must be greater than 0 and no more than 10,000."}), 400
    try:
        rounded_quantity = quantity.quantize(Decimal("0.01"))
    except InvalidOperation:
        return jsonify({"ok": False, "error": "Enter a quantity with no more than two decimal places."}), 400
    if quantity != rounded_quantity:
        return jsonify({"ok": False, "error": "Quantity can have at most two decimal places."}), 400
    quantity = rounded_quantity
    if delivery_area != DELIVERY_AREA:
        return jsonify({"ok": False, "error": f"Delivery is only available in {DELIVERY_AREA}."}), 400
    if not address or len(address) > 255 or not phone or len(phone) > 30:
        return jsonify({"ok": False, "error": "Enter a delivery address and phone number."}), 400

    fuel = query(
        "SELECT type_id, name, price, unit FROM fuel_type WHERE type_id = %s AND is_active = 1",
        (type_id,),
        fetch="one",
    )
    if not fuel:
        return jsonify({"ok": False, "error": "That fuel is not currently available for ordering."}), 400
    if vehicle_id:
        vehicle = query("SELECT veh_id FROM vehicle WHERE veh_id = %s AND cust_id = %s",
                        (vehicle_id, customer_id), fetch="one")
        if not vehicle:
            return jsonify({"ok": False, "error": "Select one of your own registered vehicles."}), 400

    conn = get_db()
    try:
        cur = conn.cursor()
        if app.config["DB_BACKEND"] == "mysql":
            conn.begin()
            execute_sql(
                cur,
                "SELECT tank_id, level FROM fuel_tank WHERE type_id = %s AND level > 0 ORDER BY tank_id FOR UPDATE",
                (type_id,),
            )
        else:
            cur.execute("BEGIN IMMEDIATE")
            execute_sql(
                cur,
                "SELECT tank_id, level FROM fuel_tank WHERE type_id = %s AND level > 0 ORDER BY tank_id",
                (type_id,),
            )
        tanks = cur.fetchall()
        available = sum((Decimal(str(tank["level"])) for tank in tanks), Decimal("0"))
        if quantity > available:
            conn.rollback()
            return jsonify({"ok": False, "error": f"Only {available:.2f} {fuel['unit']} is available for delivery."}), 409

        total_amount = (quantity * Decimal(str(fuel["price"]))).quantize(Decimal("0.01"))
        execute_sql(
            cur,
            """INSERT INTO delivery_orders
               (cust_id, type_id, vehicle_id, quantity, unit, unit_price, total_amount,
                delivery_area, delivery_address, delivery_phone, payment_method, status)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Cash on delivery', 'confirmed')""",
            (customer_id, type_id, vehicle_id, float(quantity), fuel["unit"], fuel["price"],
             float(total_amount), DELIVERY_AREA, address, phone),
        )
        order_id = cur.lastrowid
        remaining = quantity
        for tank in tanks:
            if remaining <= 0:
                break
            take = min(remaining, Decimal(str(tank["level"])))
            execute_sql(
                cur,
                "UPDATE fuel_tank SET level = level - %s WHERE tank_id = %s AND level >= %s",
                (float(take), tank["tank_id"], float(take)),
            )
            if cur.rowcount != 1:
                raise RuntimeError("Fuel stock changed while placing the delivery order.")
            execute_sql(
                cur,
                "INSERT INTO delivery_order_stock (order_id, tank_id, quantity) VALUES (%s, %s, %s)",
                (order_id, tank["tank_id"], float(take)),
            )
            remaining -= take
        if remaining > 0:
            raise RuntimeError("Unable to reserve the requested fuel quantity.")
        conn.commit()
        return jsonify({"ok": True, "order_id": order_id, "status": "confirmed",
                        "total_amount": float(total_amount), "delivery_area": DELIVERY_AREA}), 201
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@app.route("/api/customer/reviews", methods=["GET", "POST"])
@customer_login_required
def api_customer_reviews():
    customer_id = session["customer_id"]
    if request.method == "GET":
        return jsonify(query(
            """SELECT review_id, rating, comment, is_approved, created_at
               FROM customer_reviews WHERE cust_id = %s ORDER BY created_at DESC""",
            (customer_id,),
        ))

    data = request.get_json(silent=True) or {}
    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Choose a rating from 1 to 5."}), 400
    comment = (data.get("comment") or "").strip()
    if rating < 1 or rating > 5 or not comment or len(comment) > 2000:
        return jsonify({"ok": False, "error": "Enter a review (up to 2,000 characters) and choose a rating from 1 to 5."}), 400
    review_id = query(
        "INSERT INTO customer_reviews (cust_id, rating, comment) VALUES (%s, %s, %s)",
        (customer_id, rating, comment),
        fetch=None,
    )
    return jsonify({"ok": True, "review_id": review_id, "message": "Your review was submitted for admin approval."}), 201


@app.route("/api/feedback", methods=["POST"])
@customer_login_required
def api_feedback():
    return api_customer_reviews()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

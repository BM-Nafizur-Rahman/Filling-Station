# FuelStation — Filling Station Website

A full-stack website for a filling / petrol station: a modern public site (live fuel
prices, services, gallery, testimonials, contact form) plus a password-protected
admin dashboard to customize everything — no code editing required after setup.

- **Backend:** Python (Flask)
- **Database:** MySQL
- **Frontend:** HTML/CSS/JS (server-rendered with Jinja2, no build step)

---

## 1. Requirements

- Python 3.9+
- MySQL Server 8.0+ (or MariaDB 10.4+) running locally or remotely

## 2. Set up the database

```bash
mysql -u root -p < schema.sql   # creates the `fuelstation` database + tables
mysql -u root -p < seed.sql     # loads sample fuel prices, services, testimonials
```

## 3. Install Python dependencies

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 4. Configure the database connection

The app reads its MySQL credentials from environment variables (see `config.py`).
Either export them, or create a `.env` file (loaded automatically):

```
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=fuelstation
SECRET_KEY=some-long-random-string
```

## 5. Create your admin login

Passwords are hashed. Admin accounts cannot be registered from the website; only
someone with trusted access to the project/server terminal can create or reset one.
Run the script without a password argument so it prompts for the password securely:

```powershell
python create_admin.py
```

Follow the prompts for a username, name, and password. Use a password with at
least 12 characters. Do not share the server terminal or admin credentials.

## 6. Run it

```powershell
python app.py
```

- Public site: **http://localhost:5000**
- Admin dashboard: **http://localhost:5000/admin** (log in with the account from step 5)

## 7. Run locally with XAMPP

For a local XAMPP installation at `C:\xampp`, run `setup_xampp.bat` once. It starts
MySQL and Apache, creates/imports the database, enables Apache proxy support, and
registers `xampp_apache.conf`.

Install Python packages, start the Flask server, and then open the XAMPP URL:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
start_local.bat
```

- Public site: **http://localhost/**
- Admin dashboard: **http://localhost/admin**
- Direct Flask server: **http://127.0.0.1:5000/**

The app uses XAMPP MySQL by default through `.env`. To use SQLite instead, set
`DB_BACKEND=sqlite` in `.env`.

---

## What you can customize from the admin dashboard

No code changes needed for day-to-day updates:

- **Fuel Prices** — add/edit/hide fuel or gas grades and their per-unit price; shown
  live on the homepage's pump-display card.
- **Fuel Stock** — update tank levels and capacities; customer delivery orders reserve
  stock, and cancelling an order restores its reserved quantity.
- **Delivery Orders** — view customer orders and update their fulfilment status.
- **Customer Reviews** — approve or hide customer-submitted reviews on the homepage.
- **Services** — add/edit/hide services (car wash, tyre check, EV charging, etc.),
  each with a title, description and icon.
- **Testimonials** — manage customer reviews shown on the homepage.
- **Messages** — read enquiries submitted through the public contact form.
- **Site Settings** — station name, tagline, phone, email, address, opening hours,
  Facebook link, and the site's two theme colors (accent + secondary) — change
  these and the whole site's look updates instantly.
- **Security** — change the admin password.

## Customer accounts

Customers can register or log in from the homepage's **Customer** button. Their
account includes profile and vehicle details, recorded fuel-sale history with
date filters and lifetime totals per fuel type, and home-delivery ordering with
cash on delivery in Benapole Municipality. Orders are confirmed immediately,
reserve available tank stock, and appear in the admin dashboard; cancelling an
order restores the reserved stock. Customer reviews stay private until an admin
approves them for the homepage. Purchase history only includes fuel sales already
recorded against that customer's account. The application creates the customer
feature tables automatically at startup for existing MySQL installations; fresh
installations also get them from `schema.sql`.

## Project structure

```
fuelstation/
├── app.py                  # Flask app: routes, public API, admin API
├── config.py                # DB / secret-key configuration (env vars)
├── create_admin.py          # CLI tool to create/reset the admin login
├── schema.sql                # Database schema
├── seed.sql                  # Sample starter content
├── requirements.txt
├── templates/
│   ├── index.html             # Public homepage
│   ├── _icons.html            # Shared inline-SVG service icons
│   └── admin/
│       ├── login.html
│       └── dashboard.html
└── static/
    ├── css/style.css          # Public site styles
    ├── css/admin.css          # Admin dashboard styles
    └── js/main.js, admin.js
```

## Notes on going to production

- Set `debug=False` in `app.py` and run behind a real WSGI server (gunicorn/uWSGI)
  and a reverse proxy (nginx).
- Set a strong, random `SECRET_KEY` and never commit `.env` to source control.
- Use a dedicated MySQL user with only the privileges this app needs, rather than `root`.
- Serve the site over HTTPS so the admin login and session cookie are protected.

-- ============================================================
--  FuelStation Database Schema
--  Matches the project relational model and site requirements
--  Run once: mysql -u root -p < schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS fuelstation
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE fuelstation;

CREATE TABLE IF NOT EXISTS admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100),
    phone VARCHAR(30),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS supplier (
    supp_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(30)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fuel_station (
    station_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    address VARCHAR(255)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fuel_type (
    type_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    price DECIMAL(10,2) NOT NULL,
    unit VARCHAR(20) DEFAULT 'Litre',
    display_order INT DEFAULT 0,
    is_active TINYINT(1) DEFAULT 1,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fuel_purchase (
    purch_id INT AUTO_INCREMENT PRIMARY KEY,
    liters DECIMAL(12,2) NOT NULL,
    cost DECIMAL(12,2) NOT NULL,
    admin_id INT NOT NULL,
    supp_id INT NOT NULL,
    type_id INT NOT NULL,
    purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_purchase_admin FOREIGN KEY (admin_id) REFERENCES admins(admin_id),
    CONSTRAINT fk_purchase_supplier FOREIGN KEY (supp_id) REFERENCES supplier(supp_id),
    CONSTRAINT fk_purchase_fuel_type FOREIGN KEY (type_id) REFERENCES fuel_type(type_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS employee (
    emp_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    job_role VARCHAR(100),
    admin_id INT,
    station_id INT,
    CONSTRAINT fk_employee_admin FOREIGN KEY (admin_id) REFERENCES admins(admin_id),
    CONSTRAINT fk_employee_station FOREIGN KEY (station_id) REFERENCES fuel_station(station_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS customer (
    cust_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(30)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_account (
    acct_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL,
    admin_id INT,
    cust_id INT,
    CONSTRAINT fk_account_admin FOREIGN KEY (admin_id) REFERENCES admins(admin_id),
    CONSTRAINT fk_account_customer FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
    CONSTRAINT chk_account_owner CHECK ((admin_id IS NOT NULL AND cust_id IS NULL) OR (admin_id IS NULL AND cust_id IS NOT NULL))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS login_session (
    session_no INT AUTO_INCREMENT PRIMARY KEY,
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    acct_id INT,
    CONSTRAINT fk_session_account FOREIGN KEY (acct_id) REFERENCES user_account(acct_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fuel_tank (
    tank_id INT AUTO_INCREMENT PRIMARY KEY,
    capacity DECIMAL(12,2) NOT NULL,
    level DECIMAL(12,2) NOT NULL DEFAULT 0,
    station_id INT,
    type_id INT,
    CONSTRAINT fk_tank_station FOREIGN KEY (station_id) REFERENCES fuel_station(station_id),
    CONSTRAINT fk_tank_type FOREIGN KEY (type_id) REFERENCES fuel_type(type_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pump (
    pump_no INT PRIMARY KEY,
    tank_id INT,
    status VARCHAR(30) DEFAULT 'active',
    model VARCHAR(100),
    CONSTRAINT fk_pump_tank FOREIGN KEY (tank_id) REFERENCES fuel_tank(tank_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS vehicle (
    veh_id INT AUTO_INCREMENT PRIMARY KEY,
    plate_no VARCHAR(30) NOT NULL UNIQUE,
    type VARCHAR(50),
    cust_id INT,
    CONSTRAINT fk_vehicle_customer FOREIGN KEY (cust_id) REFERENCES customer(cust_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fuel_sale (
    sale_id INT AUTO_INCREMENT PRIMARY KEY,
    liters DECIMAL(12,2) NOT NULL,
    sale_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    cust_id INT,
    emp_id INT,
    tank_id INT,
    pump_no INT,
    CONSTRAINT fk_sale_customer FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
    CONSTRAINT fk_sale_employee FOREIGN KEY (emp_id) REFERENCES employee(emp_id),
    CONSTRAINT fk_sale_tank FOREIGN KEY (tank_id) REFERENCES fuel_tank(tank_id),
    CONSTRAINT fk_sale_pump FOREIGN KEY (pump_no) REFERENCES pump(pump_no)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payment (
    pay_id INT AUTO_INCREMENT PRIMARY KEY,
    method VARCHAR(30) NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sale_id INT,
    CONSTRAINT fk_payment_sale FOREIGN KEY (sale_id) REFERENCES fuel_sale(sale_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS invoice (
    sale_id INT NOT NULL,
    inv_no VARCHAR(50) NOT NULL,
    inv_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (sale_id, inv_no),
    CONSTRAINT fk_invoice_sale FOREIGN KEY (sale_id) REFERENCES fuel_sale(sale_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS feedback (
    fb_id INT AUTO_INCREMENT PRIMARY KEY,
    rating TINYINT NOT NULL,
    comment TEXT,
    cust_id INT,
    CONSTRAINT fk_feedback_customer FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
    CONSTRAINT chk_feedback_rating CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS delivery_orders (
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
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS delivery_order_stock (
    allocation_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    tank_id INT NOT NULL,
    quantity DECIMAL(12,2) NOT NULL,
    CONSTRAINT fk_delivery_stock_order FOREIGN KEY (order_id) REFERENCES delivery_orders(order_id),
    CONSTRAINT fk_delivery_stock_tank FOREIGN KEY (tank_id) REFERENCES fuel_tank(tank_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS customer_reviews (
    review_id INT AUTO_INCREMENT PRIMARY KEY,
    cust_id INT NOT NULL,
    rating TINYINT NOT NULL,
    comment TEXT NOT NULL,
    is_approved TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_customer_review_customer FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
    CONSTRAINT chk_customer_review_rating CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS site_settings (
    setting_key VARCHAR(100) PRIMARY KEY,
    setting_value TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS services (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    description TEXT,
    icon VARCHAR(50) DEFAULT 'fuel',
    display_order INT DEFAULT 0,
    is_active TINYINT(1) DEFAULT 1
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS testimonials (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    rating TINYINT DEFAULT 5,
    is_active TINYINT(1) DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS gallery (
    id INT AUTO_INCREMENT PRIMARY KEY,
    image_url VARCHAR(255) NOT NULL,
    caption VARCHAR(150),
    display_order INT DEFAULT 0,
    is_active TINYINT(1) DEFAULT 1
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS contact_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone VARCHAR(30),
    subject VARCHAR(150),
    message TEXT NOT NULL,
    is_read TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

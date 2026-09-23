-- ============================================================
--  Seed data — sample content so the site looks complete
--  immediately. Edit freely, or manage everything later from
--  the /admin dashboard instead.
--  Run after schema.sql:  mysql -u root -p < seed.sql
-- ============================================================

USE fuelstation;

-- NOTE: the admin login is NOT created here, because passwords must be
-- hashed by Werkzeug at creation time, not hand-written into SQL.
-- After running this file, create your admin account with:
--     python create_admin.py admin YourStrongPassword "Station Manager"

INSERT INTO site_settings (setting_key, setting_value) VALUES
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
ON DUPLICATE KEY UPDATE setting_key = setting_key;

INSERT INTO fuel_prices (fuel_name, price, unit, display_order) VALUES
('Octane', 165.60, 'Litre', 1),
('Petrol', 160.60, 'Litre', 2),
('Diesel', 135.60, 'Litre', 3),
('LPG', 73.63, 'Kg', 4);

INSERT INTO services (title, description, icon, display_order) VALUES
('Full-Service Fueling', 'Pull up and we handle the rest — attendants fill, check oil and clean your windscreen.', 'fuel', 1),
('Tyre & Air Check', 'Free air pressure checks and top-ups at every pump lane.', 'tyre', 2),
('Car Wash Bay', 'Quick exterior wash or full interior detail while you wait.', 'wash', 3),
('EV Charging', 'Fast DC chargers alongside our fuel lanes for hybrid and electric vehicles.', 'bolt', 4),
('Convenience Store', 'Snacks, drinks, essentials and hot coffee, open the same hours as the forecourt.', 'store', 5),
('Lubricant & Oil Change', 'Engine oil, coolant and filter changes done in under 20 minutes.', 'oil', 6);

INSERT INTO testimonials (customer_name, message, rating) VALUES
('Rafiq Hasan', 'Quickest fill-up on the highway, and the attendants actually check your tyres without being asked.', 5),
('Nusrat Jahan', 'Clean forecourt, honest pricing, and the convenience store has saved me on more than one road trip.', 5),
('Imran Kabir', 'Switched here after the EV charger opened — reliable and never crowded.', 4);

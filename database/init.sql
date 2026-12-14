-- Create the users table.
-- Registration and login will use this table in Lesson 8.

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'customer',
    -- Default daily working hours for providers.
    opening_time TIME NOT NULL DEFAULT '09:00:00',

    closing_time TIME NOT NULL DEFAULT '17:00:00',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Store services offered by providers.

CREATE TABLE IF NOT EXISTS services (
    id INT AUTO_INCREMENT PRIMARY KEY,
    provider_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(100) NOT NULL,
    duration_minutes INT NOT NULL,
    price DECIMAL(8, 2) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (provider_id)
        REFERENCES users(id)
);

-- Store customer appointments.

CREATE TABLE IF NOT EXISTS appointments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    service_id INT NOT NULL,
    appointment_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'booked',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (customer_id)
        REFERENCES users(id),

    FOREIGN KEY (service_id)
        REFERENCES services(id)
);


-- Create a temporary provider for sample services.
INSERT IGNORE INTO users
    (id, full_name, email, password_hash, role)
VALUES
    (1, 'Sample Provider', 'sample@slotwise.test', 'not-a-real-password', 'provider');

-- Add sample services.
INSERT INTO services
    (provider_id, name, category, duration_minutes, price, description)
VALUES
    (1, 'Haircut', 'Barber', 30, 20.00, 'A standard haircut service'),
    (1, 'Beauty Treatment', 'Beauty', 60, 40.00, 'A sample beauty treatment'),
    (1, 'Tutoring Session', 'Education', 45, 25.00, 'A sample tutoring session');
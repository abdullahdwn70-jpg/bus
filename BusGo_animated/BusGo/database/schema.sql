CREATE DATABASE IF NOT EXISTS busgo CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE busgo;

CREATE TABLE users (
 user_id INT AUTO_INCREMENT PRIMARY KEY,
 full_name VARCHAR(100) NOT NULL,
 email VARCHAR(150) NOT NULL UNIQUE,
 phone VARCHAR(25),
 password_hash VARCHAR(255) NOT NULL,
 role ENUM('customer','admin') NOT NULL DEFAULT 'customer',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE cities (
 city_id INT AUTO_INCREMENT PRIMARY KEY,
 city_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE buses (
 bus_id INT AUTO_INCREMENT PRIMARY KEY,
 bus_name VARCHAR(100) NOT NULL,
 bus_number VARCHAR(30) NOT NULL UNIQUE,
 bus_type VARCHAR(40) NOT NULL DEFAULT 'Standard',
 total_seats INT NOT NULL,
 status ENUM('active','inactive') NOT NULL DEFAULT 'active',
 CHECK(total_seats > 0)
) ENGINE=InnoDB;

CREATE TABLE seats (
 seat_id INT AUTO_INCREMENT PRIMARY KEY,
 bus_id INT NOT NULL,
 seat_number VARCHAR(10) NOT NULL,
 UNIQUE KEY uq_bus_seat (bus_id, seat_number),
 UNIQUE KEY uq_bus_seat_id (bus_id, seat_id),
 FOREIGN KEY (bus_id) REFERENCES buses(bus_id)
) ENGINE=InnoDB;

CREATE TABLE routes (
 route_id INT AUTO_INCREMENT PRIMARY KEY,
 source_city_id INT NOT NULL,
 destination_city_id INT NOT NULL,
 distance_km DECIMAL(8,2),
 FOREIGN KEY (source_city_id) REFERENCES cities(city_id),
 FOREIGN KEY (destination_city_id) REFERENCES cities(city_id),
 UNIQUE KEY uq_route (source_city_id, destination_city_id),
 CHECK(source_city_id <> destination_city_id)
) ENGINE=InnoDB;

CREATE TABLE trips (
 trip_id INT AUTO_INCREMENT PRIMARY KEY,
 bus_id INT NOT NULL,
 route_id INT NOT NULL,
 departure_time DATETIME NOT NULL,
 arrival_time DATETIME NOT NULL,
 fare DECIMAL(10,2) NOT NULL,
 status ENUM('scheduled','completed','cancelled') NOT NULL DEFAULT 'scheduled',
 FOREIGN KEY (bus_id) REFERENCES buses(bus_id),
 FOREIGN KEY (route_id) REFERENCES routes(route_id),
 UNIQUE KEY uq_trip_bus (trip_id,bus_id),
 CHECK(arrival_time > departure_time),
 CHECK(fare >= 0)
) ENGINE=InnoDB;

CREATE TABLE trip_seats (
 trip_seat_id INT AUTO_INCREMENT PRIMARY KEY,
 trip_id INT NOT NULL,
 bus_id INT NOT NULL,
 seat_id INT NOT NULL,
 seat_status ENUM('available','held','booked') NOT NULL DEFAULT 'available',
 FOREIGN KEY (trip_id,bus_id) REFERENCES trips(trip_id,bus_id),
 FOREIGN KEY (bus_id,seat_id) REFERENCES seats(bus_id,seat_id),
 UNIQUE KEY uq_trip_seat (trip_id,seat_id),
 INDEX idx_trip_status (trip_id,seat_status)
) ENGINE=InnoDB;

CREATE TABLE bookings (
 booking_id INT AUTO_INCREMENT PRIMARY KEY,
 booking_reference VARCHAR(32) NOT NULL UNIQUE,
 user_id INT NOT NULL,
 trip_id INT NOT NULL,
 booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 total_amount DECIMAL(10,2) NOT NULL,
 booking_status ENUM('pending','confirmed','cancelled','expired') NOT NULL DEFAULT 'pending',
 FOREIGN KEY (user_id) REFERENCES users(user_id),
 FOREIGN KEY (trip_id) REFERENCES trips(trip_id),
 CHECK(total_amount >= 0),
 INDEX idx_user_booking (user_id,booking_date)
) ENGINE=InnoDB;

CREATE TABLE booking_seats (
 booking_seat_id INT AUTO_INCREMENT PRIMARY KEY,
 booking_id INT NOT NULL,
 trip_seat_id INT NOT NULL,
 seat_price DECIMAL(10,2) NOT NULL,
 FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
 FOREIGN KEY (trip_seat_id) REFERENCES trip_seats(trip_seat_id),
 UNIQUE KEY uq_booking_trip_seat (booking_id,trip_seat_id),
 CHECK(seat_price >= 0)
) ENGINE=InnoDB;

CREATE TABLE payments (
 payment_id INT AUTO_INCREMENT PRIMARY KEY,
 booking_id INT NOT NULL,
 gateway VARCHAR(30) NOT NULL DEFAULT 'safepay',
 gateway_reference VARCHAR(100),
 amount DECIMAL(10,2) NOT NULL,
 currency CHAR(3) NOT NULL DEFAULT 'PKR',
 payment_method VARCHAR(30) NOT NULL DEFAULT 'online',
 payment_status ENUM('pending','paid','failed','refunded') NOT NULL DEFAULT 'pending',
 transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
 UNIQUE KEY uq_gateway_ref (gateway,gateway_reference),
 CHECK(amount >= 0)
) ENGINE=InnoDB;

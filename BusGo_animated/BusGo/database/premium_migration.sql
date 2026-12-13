-- BusGo premium platform migration
-- Adapted to the existing schema: cities/buses/bookings/users/trips/payments
-- are retained. Existing routes table is reused and enhanced in place.

USE busgo;

ALTER TABLE users
  ADD COLUMN updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  ADD INDEX idx_users_role (role);

ALTER TABLE buses
  ADD INDEX idx_buses_status (status);

ALTER TABLE routes
  ADD COLUMN estimated_duration VARCHAR(30) NULL AFTER distance_km,
  ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1 AFTER estimated_duration,
  ADD COLUMN created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ADD COLUMN updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  ADD INDEX idx_routes_active (is_active);

CREATE TABLE IF NOT EXISTS destinations (
  destination_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  city_name VARCHAR(100) NOT NULL,
  country VARCHAR(100) NOT NULL DEFAULT 'Pakistan',
  description VARCHAR(500) NULL,
  image VARCHAR(500) NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_destination_city (city_name),
  INDEX idx_destination_active (is_active)
) ENGINE=InnoDB;

-- Existing database already provides `amenities` and `bus_amenities`
-- as the amenity catalog and bus/amenity mapping. No duplicate table
-- is created here.

CREATE TABLE IF NOT EXISTS bus_images (
  image_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  bus_id INT NOT NULL,
  image_url VARCHAR(500) NOT NULL,
  image_type VARCHAR(30) NOT NULL DEFAULT 'gallery',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_bus_image (bus_id),
  CONSTRAINT fk_bus_image_bus FOREIGN KEY (bus_id) REFERENCES buses(bus_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS coupons (
  coupon_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  coupon_code VARCHAR(40) NOT NULL,
  discount_type ENUM('percentage','fixed') NOT NULL,
  discount_value DECIMAL(10,2) NOT NULL,
  expiry_date DATE NOT NULL,
  usage_limit INT UNSIGNED NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_coupon_code (coupon_code),
  INDEX idx_coupon_active_expiry (is_active, expiry_date),
  CHECK (discount_value >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reviews (
  review_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  bus_id INT NOT NULL,
  rating TINYINT UNSIGNED NOT NULL,
  review_text VARCHAR(1000) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_user_bus_review (user_id, bus_id),
  INDEX idx_review_bus (bus_id),
  CONSTRAINT fk_review_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT fk_review_bus FOREIGN KEY (bus_id) REFERENCES buses(bus_id) ON DELETE CASCADE,
  CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notifications (
  notification_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  title VARCHAR(150) NOT NULL,
  message VARCHAR(500) NOT NULL,
  notification_type VARCHAR(40) NOT NULL DEFAULT 'general',
  is_read TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_notification_user_read (user_id, is_read, created_at),
  CONSTRAINT fk_notification_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS support_tickets (
  ticket_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  subject VARCHAR(180) NOT NULL,
  description VARCHAR(2000) NOT NULL,
  status ENUM('open','in_progress','resolved','closed') NOT NULL DEFAULT 'open',
  priority ENUM('low','medium','high','urgent') NOT NULL DEFAULT 'medium',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_ticket_status_priority (status, priority),
  CONSTRAINT fk_support_ticket_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Existing database already provides `support_ticket_messages`,
-- `payment_refunds`, `saved_routes`, and `operators` for replies,
-- refunds, favorites, and partner management. No duplicate tables
-- are created here.

CREATE TABLE IF NOT EXISTS activity_logs (
  log_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  action VARCHAR(100) NOT NULL,
  description VARCHAR(1000) NULL,
  ip_address VARCHAR(45) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_activity_user_created (user_id, created_at),
  CONSTRAINT fk_activity_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;

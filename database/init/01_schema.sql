CREATE DATABASE IF NOT EXISTS travel_companion CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE travel_companion;

CREATE TABLE IF NOT EXISTS users (
 user_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 full_name VARCHAR(100) NOT NULL,
 email VARCHAR(190) NOT NULL,
 password_hash VARCHAR(255) NOT NULL,
 account_status ENUM('active','suspended','closed') NOT NULL DEFAULT 'active',
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (user_id), CONSTRAINT uq_users_email UNIQUE (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_profiles (
 user_id BIGINT UNSIGNED NOT NULL,
 phone VARCHAR(20) NULL, date_of_birth DATE NULL, gender VARCHAR(30) NULL,
 present_address VARCHAR(255) NULL, permanent_address VARCHAR(255) NULL,
 institution VARCHAR(160) NULL, department VARCHAR(120) NULL, student_id VARCHAR(80) NULL,
 batch_year SMALLINT UNSIGNED NULL, occupation VARCHAR(120) NULL, blood_group VARCHAR(5) NULL,
 emergency_contact_name VARCHAR(100) NULL, emergency_contact_phone VARCHAR(20) NULL,
 emergency_contact_relationship VARCHAR(60) NULL, bio VARCHAR(500) NULL,
 profile_photo_path VARCHAR(255) NULL,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (user_id),
 CONSTRAINT uq_user_profiles_phone UNIQUE (phone),
 CONSTRAINT fk_user_profiles_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS locations (
 location_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 city VARCHAR(100) NOT NULL,
 region VARCHAR(100) NULL,
 country VARCHAR(100) NOT NULL DEFAULT 'Bangladesh',
 display_name VARCHAR(255) NULL,
 latitude DECIMAL(10,7) NULL,
 longitude DECIMAL(10,7) NULL,
 provider VARCHAR(30) NULL,
 provider_place_id VARCHAR(128) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (location_id),
 CONSTRAINT uq_locations_city_region_country UNIQUE (city,region,country),
 CONSTRAINT uq_locations_provider_place UNIQUE (provider,provider_place_id),
 CONSTRAINT chk_location_coordinates CHECK (
   (latitude IS NULL AND longitude IS NULL) OR
   (latitude IS NOT NULL AND longitude IS NOT NULL)
 )
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS trips (
 trip_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 owner_user_id BIGINT UNSIGNED NOT NULL,
 origin_location_id BIGINT UNSIGNED NOT NULL,
 destination_location_id BIGINT UNSIGNED NOT NULL,
 departure_at DATETIME NOT NULL,
 seats_available TINYINT UNSIGNED NOT NULL DEFAULT 1,
 trip_status ENUM('open','full','cancelled','completed') NOT NULL DEFAULT 'open',
 notes VARCHAR(500) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (trip_id),
 CONSTRAINT fk_trips_owner FOREIGN KEY (owner_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 CONSTRAINT fk_trips_origin FOREIGN KEY (origin_location_id) REFERENCES locations(location_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 CONSTRAINT fk_trips_destination FOREIGN KEY (destination_location_id) REFERENCES locations(location_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 CONSTRAINT chk_trip_seats CHECK (seats_available <= 20),
 CONSTRAINT chk_open_trip_has_seat CHECK (trip_status <> 'open' OR seats_available > 0),
 INDEX idx_trips_origin_departure_status (origin_location_id,departure_at,trip_status),
 INDEX idx_trips_owner_departure (owner_user_id,departure_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS trip_stops (
 trip_stop_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 trip_id BIGINT UNSIGNED NOT NULL,
 location_id BIGINT UNSIGNED NOT NULL,
 stop_order SMALLINT UNSIGNED NOT NULL,
 stop_type ENUM('origin','intermediate','destination') NOT NULL,
 estimated_arrival DATETIME NULL,
 PRIMARY KEY (trip_stop_id),
 CONSTRAINT fk_trip_stops_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_trip_stops_location FOREIGN KEY (location_id) REFERENCES locations(location_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 CONSTRAINT uq_trip_stop_order UNIQUE (trip_id,stop_order),
 CONSTRAINT uq_trip_stop_location UNIQUE (trip_id,location_id),
 CONSTRAINT chk_trip_stop_order CHECK (stop_order >= 1),
 CONSTRAINT chk_trip_stop_type_order CHECK (
  (stop_type <> 'origin' OR stop_order = 1) AND
  (stop_type <> 'intermediate' OR stop_order > 1) AND
  (stop_type <> 'destination' OR stop_order > 1)
 ),
 INDEX idx_trip_stops_location_trip (location_id,trip_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS trip_route_geometry (
 trip_id BIGINT UNSIGNED NOT NULL,
 provider VARCHAR(30) NOT NULL,
 profile VARCHAR(20) NOT NULL DEFAULT 'drive',
 geometry_json JSON NOT NULL,
 distance_m DECIMAL(12,2) NULL,
 duration_s DECIMAL(12,2) NULL,
 calculated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (trip_id),
 CONSTRAINT fk_trip_route_geometry_trip FOREIGN KEY (trip_id)
   REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT chk_trip_route_distance CHECK (distance_m IS NULL OR distance_m >= 0),
 CONSTRAINT chk_trip_route_duration CHECK (duration_s IS NULL OR duration_s >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS travel_preferences (
 preference_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 user_id BIGINT UNSIGNED NOT NULL,
 travel_style ENUM('quiet','social','flexible') NOT NULL DEFAULT 'flexible',
 luggage_size ENUM('small','medium','large') NOT NULL DEFAULT 'medium',
 preferred_contact ENUM('in_app','email') NOT NULL DEFAULT 'in_app',
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (preference_id),
 CONSTRAINT uq_preferences_user UNIQUE (user_id),
 CONSTRAINT fk_preferences_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS connection_requests (
 request_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 trip_id BIGINT UNSIGNED NOT NULL,
 requester_user_id BIGINT UNSIGNED NOT NULL,
 request_status ENUM('pending','accepted','declined','cancelled') NOT NULL DEFAULT 'pending',
 message VARCHAR(500) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 responded_at DATETIME NULL,
 PRIMARY KEY (request_id),
 CONSTRAINT fk_requests_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_requests_requester FOREIGN KEY (requester_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 CONSTRAINT uq_trip_requester_per_trip UNIQUE (trip_id,requester_user_id),
 INDEX idx_requests_trip_status_created (trip_id,request_status,created_at),
 INDEX idx_requests_requester_status (requester_user_id,request_status,created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_blocks (
 block_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 blocker_user_id BIGINT UNSIGNED NOT NULL,
 blocked_user_id BIGINT UNSIGNED NOT NULL,
 reason VARCHAR(255) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (block_id),
 CONSTRAINT fk_blocks_blocker FOREIGN KEY (blocker_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_blocks_blocked FOREIGN KEY (blocked_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT uq_user_block_pair UNIQUE (blocker_user_id,blocked_user_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS activity_logs (
 log_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 actor_user_id BIGINT UNSIGNED NULL,
 event_type VARCHAR(60) NOT NULL,
 entity_type VARCHAR(60) NOT NULL,
 entity_id BIGINT UNSIGNED NULL,
 details JSON NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (log_id),
 CONSTRAINT fk_activity_actor FOREIGN KEY (actor_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE SET NULL,
 INDEX idx_activity_created_event (created_at,event_type),
 INDEX idx_activity_entity (entity_type,entity_id)
) ENGINE=InnoDB;

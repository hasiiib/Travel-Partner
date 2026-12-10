-- Travel Companion: consolidated MySQL 8.4 DBMS submission
-- Run once against a clean MySQL instance. This script creates the database,
-- schema, fictional seed data, validation/audit triggers, views, roles and indexes.
-- Do not rerun against an existing database containing these triggers/indexes.


-- ============================================================
-- Source: database/init/01_schema.sql
-- ============================================================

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


-- ============================================================
-- Source: database/init/02_seed_data.sql
-- ============================================================

USE travel_companion;

INSERT IGNORE INTO users (user_id,full_name,email,password_hash,account_status) VALUES
(1,'Amin Rahman','amin01@example.test','seed-not-a-login-hash','active'),
(2,'Nadia Islam','nadia02@example.test','seed-not-a-login-hash','active'),
(3,'Rafi Ahmed','rafi03@example.test','seed-not-a-login-hash','active'),
(4,'Maliha Noor','maliha04@example.test','seed-not-a-login-hash','active'),
(5,'Sajid Hasan','sajid05@example.test','seed-not-a-login-hash','active'),
(6,'Tania Akter','tania06@example.test','seed-not-a-login-hash','active'),
(7,'Fahim Chowdhury','fahim07@example.test','seed-not-a-login-hash','active'),
(8,'Nusrat Jahan','nusrat08@example.test','seed-not-a-login-hash','active'),
(9,'Imran Kabir','imran09@example.test','seed-not-a-login-hash','active'),
(10,'Sohana Karim','sohana10@example.test','seed-not-a-login-hash','active'),
(11,'Arif Hossain','arif11@example.test','seed-not-a-login-hash','active'),
(12,'Mim Sultana','mim12@example.test','seed-not-a-login-hash','active'),
(13,'Tahmid Hasan','tahmid13@example.test','seed-not-a-login-hash','active'),
(14,'Anika Rahman','anika14@example.test','seed-not-a-login-hash','active'),
(15,'Shuvo Das','shuvo15@example.test','seed-not-a-login-hash','active');

INSERT IGNORE INTO locations (location_id,city,region,country) VALUES
(1,'Dhaka','Dhaka Division','Bangladesh'),(2,'Chattogram','Chattogram Division','Bangladesh'),
(3,'Cox''s Bazar','Chattogram Division','Bangladesh'),(4,'Cumilla','Chattogram Division','Bangladesh'),
(5,'Sylhet','Sylhet Division','Bangladesh'),(6,'Rajshahi','Rajshahi Division','Bangladesh'),
(7,'Khulna','Khulna Division','Bangladesh'),(8,'Barishal','Barishal Division','Bangladesh'),
(9,'Rangpur','Rangpur Division','Bangladesh'),(10,'Mymensingh','Mymensingh Division','Bangladesh'),
(11,'Gazipur','Dhaka Division','Bangladesh'),(12,'Bogura','Rajshahi Division','Bangladesh'),
(13,'Feni','Chattogram Division','Bangladesh'),(14,'Noakhali','Chattogram Division','Bangladesh'),
(15,'Bandarban','Chattogram Division','Bangladesh');

INSERT IGNORE INTO trips (trip_id,owner_user_id,origin_location_id,destination_location_id,departure_at,seats_available,trip_status,notes) VALUES
(1,1,1,3,'2027-01-10 08:00:00',2,'open','Route includes Cumilla and Chattogram.'),
(2,2,1,2,'2027-01-10 08:30:00',1,'open','Direct trip with a planned stop at Cumilla.'),
(3,3,1,4,'2027-01-11 07:00:00',2,'open','Morning departure via Gazipur.'),
(4,4,1,5,'2027-01-12 06:30:00',1,'open','North-east route via Mymensingh.'),
(5,5,1,13,'2027-01-13 09:00:00',2,'open','Trip to Feni via Cumilla.'),
(6,6,2,3,'2027-01-14 08:00:00',1,'open','Local regional trip.'),
(7,7,6,12,'2027-01-15 09:00:00',2,'open','Rajshahi to Bogura.'),
(8,8,7,8,'2027-01-16 10:00:00',1,'open','Khulna to Barishal.'),
(9,9,9,6,'2027-01-17 07:30:00',2,'open','Rangpur to Rajshahi.'),
(10,10,10,5,'2027-01-18 08:00:00',1,'open','Mymensingh to Sylhet.'),
(11,11,11,1,'2027-01-19 08:00:00',1,'open','Gazipur to Dhaka.'),
(12,12,12,9,'2027-01-20 06:00:00',2,'open','Bogura to Rangpur.'),
(13,13,13,2,'2027-01-21 11:00:00',1,'open','Feni to Chattogram.'),
(14,14,14,3,'2027-01-22 07:00:00',2,'open','Noakhali to Cox''s Bazar via Chattogram.'),
(15,15,15,2,'2027-01-23 08:00:00',1,'open','Bandarban to Chattogram.');

INSERT IGNORE INTO trip_stops (trip_stop_id,trip_id,location_id,stop_order,stop_type,estimated_arrival) VALUES
(1,1,1,1,'origin','2027-01-10 08:00:00'),(2,1,4,2,'intermediate','2027-01-10 11:00:00'),(3,1,2,3,'intermediate','2027-01-10 14:00:00'),(4,1,3,4,'destination','2027-01-10 17:00:00'),
(5,2,1,1,'origin','2027-01-10 08:30:00'),(6,2,4,2,'intermediate','2027-01-10 11:30:00'),(7,2,2,3,'destination','2027-01-10 14:30:00'),
(8,3,1,1,'origin','2027-01-11 07:00:00'),(9,3,11,2,'intermediate','2027-01-11 08:00:00'),(10,3,4,3,'destination','2027-01-11 11:00:00'),
(11,4,1,1,'origin','2027-01-12 06:30:00'),(12,4,10,2,'intermediate','2027-01-12 10:00:00'),(13,4,5,3,'destination','2027-01-12 14:00:00'),
(14,5,1,1,'origin','2027-01-13 09:00:00'),(15,5,4,2,'intermediate','2027-01-13 12:00:00'),(16,5,13,3,'destination','2027-01-13 14:00:00'),
(17,6,2,1,'origin','2027-01-14 08:00:00'),(18,6,13,2,'intermediate','2027-01-14 09:00:00'),(19,6,3,3,'destination','2027-01-14 12:00:00'),
(20,7,6,1,'origin','2027-01-15 09:00:00'),(21,7,12,2,'destination','2027-01-15 12:00:00'),
(22,8,7,1,'origin','2027-01-16 10:00:00'),(23,8,8,2,'destination','2027-01-16 14:00:00'),
(24,9,9,1,'origin','2027-01-17 07:30:00'),(25,9,12,2,'intermediate','2027-01-17 09:00:00'),(26,9,6,3,'destination','2027-01-17 12:00:00'),
(27,10,10,1,'origin','2027-01-18 08:00:00'),(28,10,5,2,'destination','2027-01-18 13:00:00'),
(29,11,11,1,'origin','2027-01-19 08:00:00'),(30,11,1,2,'destination','2027-01-19 09:00:00'),
(31,12,12,1,'origin','2027-01-20 06:00:00'),(32,12,9,2,'destination','2027-01-20 10:00:00'),
(33,13,13,1,'origin','2027-01-21 11:00:00'),(34,13,2,2,'destination','2027-01-21 13:00:00'),
(35,14,14,1,'origin','2027-01-22 07:00:00'),(36,14,2,2,'intermediate','2027-01-22 10:00:00'),(37,14,3,3,'destination','2027-01-22 13:00:00'),
(38,15,15,1,'origin','2027-01-23 08:00:00'),(39,15,2,2,'destination','2027-01-23 10:00:00');

INSERT IGNORE INTO travel_preferences (preference_id,user_id,travel_style,luggage_size,preferred_contact) VALUES
(1,1,'social','medium','in_app'),(2,2,'quiet','small','in_app'),(3,3,'flexible','large','email'),
(4,4,'quiet','medium','in_app'),(5,5,'social','small','email'),(6,6,'flexible','medium','in_app'),
(7,7,'social','large','in_app'),(8,8,'quiet','small','email'),(9,9,'flexible','medium','in_app'),
(10,10,'social','medium','email'),(11,11,'quiet','small','in_app'),(12,12,'flexible','large','in_app'),
(13,13,'social','medium','email'),(14,14,'quiet','large','in_app'),(15,15,'flexible','small','email');

INSERT IGNORE INTO connection_requests (request_id,trip_id,requester_user_id,request_status,message,created_at) VALUES
(1,1,2,'pending','I am travelling along part of your route.','2026-12-01 10:00:00'),
(2,2,1,'accepted','Can we coordinate the trip?','2026-12-01 11:00:00'),
(3,3,4,'declined','Looking for a travel companion.','2026-12-02 09:00:00'),
(4,4,5,'pending','Would like to join your route.','2026-12-02 10:00:00'),
(5,5,3,'cancelled','Plans changed.','2026-12-02 11:00:00'),
(6,6,1,'pending','Are you accepting companions?','2026-12-03 08:00:00'),
(7,7,8,'accepted','Interested in sharing the journey.','2026-12-03 09:00:00'),
(8,8,9,'pending','Please let me know your plan.','2026-12-03 10:00:00'),
(9,9,10,'declined','Can I travel with you?','2026-12-03 11:00:00'),
(10,10,11,'pending','I have a similar destination.','2026-12-04 08:00:00'),
(11,11,12,'accepted','Can we coordinate departure?','2026-12-04 09:00:00'),
(12,12,13,'pending','I would like to connect.','2026-12-04 10:00:00'),
(13,13,14,'cancelled','I cannot make this trip.','2026-12-04 11:00:00'),
(14,14,15,'pending','Is there a seat available?','2026-12-05 08:00:00'),
(15,15,1,'declined','Interested in joining.','2026-12-05 09:00:00');

INSERT IGNORE INTO user_blocks (block_id,blocker_user_id,blocked_user_id,reason) VALUES
(1,1,6,'Seed example'),(2,2,7,'Seed example'),(3,3,8,'Seed example'),
(4,4,9,'Seed example'),(5,5,10,'Seed example'),(6,6,11,'Seed example'),
(7,7,12,'Seed example'),(8,8,13,'Seed example'),(9,9,14,'Seed example'),
(10,10,15,'Seed example'),(11,11,1,'Seed example'),(12,12,2,'Seed example'),
(13,13,3,'Seed example'),(14,14,4,'Seed example'),(15,15,5,'Seed example');

INSERT INTO activity_logs (actor_user_id,event_type,entity_type,entity_id,details,created_at)
WITH RECURSIVE seq AS (
 SELECT 1 AS n
 UNION ALL SELECT n+1 FROM seq WHERE n < 130
)
SELECT MOD(n-1,15)+1,
 CASE MOD(n,4) WHEN 0 THEN 'trip_viewed' WHEN 1 THEN 'trip_created' WHEN 2 THEN 'request_sent' ELSE 'profile_viewed' END,
 CASE MOD(n,3) WHEN 0 THEN 'trip' WHEN 1 THEN 'connection_request' ELSE 'user' END,
 MOD(n-1,15)+1,
 JSON_OBJECT('seed_record',TRUE,'sequence',n),
 TIMESTAMPADD(MINUTE,n,'2026-12-01 08:00:00')
FROM seq;


-- ============================================================
-- Source: database/init/03_integrity_triggers.sql
-- ============================================================

USE travel_companion;
DELIMITER $$

CREATE TRIGGER trg_trips_validate_bi
BEFORE INSERT ON trips
FOR EACH ROW
BEGIN
    IF NEW.origin_location_id = NEW.destination_location_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip origin and destination must be different';
    END IF;
    IF NEW.trip_status = 'open' AND NEW.seats_available = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'An open trip must have at least one available seat';
    END IF;
END$$

CREATE TRIGGER trg_trips_validate_bu
BEFORE UPDATE ON trips
FOR EACH ROW
BEGIN
    IF NEW.origin_location_id = NEW.destination_location_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip origin and destination must be different';
    END IF;
    IF NEW.trip_status = 'open' AND NEW.seats_available = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'An open trip must have at least one available seat';
    END IF;
    IF NEW.origin_location_id <> OLD.origin_location_id
       OR NEW.destination_location_id <> OLD.destination_location_id THEN
        IF EXISTS (SELECT 1 FROM trip_stops WHERE trip_id = OLD.trip_id) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Delete and recreate the trip to change endpoints after route stops exist';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_trip_stops_validate_bi
BEFORE INSERT ON trip_stops
FOR EACH ROW
BEGIN
    DECLARE v_origin BIGINT UNSIGNED;
    DECLARE v_destination BIGINT UNSIGNED;

    SELECT origin_location_id, destination_location_id
      INTO v_origin, v_destination
      FROM trips
     WHERE trip_id = NEW.trip_id;

    IF v_origin IS NULL OR v_destination IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip route endpoints could not be found';
    END IF;

    IF NEW.stop_type = 'origin' THEN
        IF NEW.stop_order <> 1 OR NEW.location_id <> v_origin THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Origin stop must be first and match the trip origin';
        END IF;
        IF EXISTS (SELECT 1 FROM trip_stops WHERE trip_id = NEW.trip_id AND stop_type = 'origin') THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip can have only one origin stop';
        END IF;
    ELSEIF NEW.stop_type = 'destination' THEN
        IF NEW.stop_order <= 1 OR NEW.location_id <> v_destination THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Destination stop must match the trip destination and follow the origin';
        END IF;
        IF EXISTS (SELECT 1 FROM trip_stops WHERE trip_id = NEW.trip_id AND stop_type = 'destination') THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip can have only one destination stop';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id
               AND stop_type = 'intermediate'
               AND stop_order >= NEW.stop_order
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Destination must be after every intermediate stop';
        END IF;
    ELSE
        IF NEW.stop_order <= 1 OR NEW.location_id IN (v_origin, v_destination) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Intermediate stops must be after the origin and cannot repeat endpoints';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id
               AND stop_type = 'destination'
               AND stop_order <= NEW.stop_order
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Intermediate stops must be before the destination';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_trip_stops_validate_bu
BEFORE UPDATE ON trip_stops
FOR EACH ROW
BEGIN
    DECLARE v_origin BIGINT UNSIGNED;
    DECLARE v_destination BIGINT UNSIGNED;

    IF OLD.stop_type IN ('origin', 'destination')
       AND (NEW.stop_type <> OLD.stop_type OR NEW.trip_id <> OLD.trip_id) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A route endpoint stop cannot be retyped or moved to another trip';
    END IF;

    SELECT origin_location_id, destination_location_id
      INTO v_origin, v_destination
      FROM trips
     WHERE trip_id = NEW.trip_id;

    IF v_origin IS NULL OR v_destination IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip route endpoints could not be found';
    END IF;

    IF NEW.stop_type = 'origin' THEN
        IF NEW.stop_order <> 1 OR NEW.location_id <> v_origin THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Origin stop must be first and match the trip origin';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'origin'
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip can have only one origin stop';
        END IF;
    ELSEIF NEW.stop_type = 'destination' THEN
        IF NEW.stop_order <= 1 OR NEW.location_id <> v_destination THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Destination stop must match the trip destination and follow the origin';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'destination'
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip can have only one destination stop';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'intermediate'
               AND stop_order >= NEW.stop_order
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Destination must be after every intermediate stop';
        END IF;
    ELSE
        IF NEW.stop_order <= 1 OR NEW.location_id IN (v_origin, v_destination) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Intermediate stops must be after the origin and cannot repeat endpoints';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'destination'
               AND stop_order <= NEW.stop_order
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Intermediate stops must be before the destination';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_trip_stops_validate_bd
BEFORE DELETE ON trip_stops
FOR EACH ROW
BEGIN
    IF OLD.stop_type IN ('origin', 'destination') THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A route endpoint stop cannot be deleted individually';
    END IF;
END$$

CREATE TRIGGER trg_connection_requests_validate_bi
BEFORE INSERT ON connection_requests
FOR EACH ROW
BEGIN
    DECLARE v_trip_owner BIGINT UNSIGNED;
    SELECT owner_user_id INTO v_trip_owner FROM trips WHERE trip_id = NEW.trip_id;
    IF v_trip_owner IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Referenced trip does not exist';
    END IF;
    IF NEW.requester_user_id = v_trip_owner THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip owner cannot request to join their own trip';
    END IF;
END$$

CREATE TRIGGER trg_connection_requests_validate_bu
BEFORE UPDATE ON connection_requests
FOR EACH ROW
BEGIN
    DECLARE v_trip_owner BIGINT UNSIGNED;
    SELECT owner_user_id INTO v_trip_owner FROM trips WHERE trip_id = NEW.trip_id;
    IF v_trip_owner IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Referenced trip does not exist';
    END IF;
    IF NEW.requester_user_id = v_trip_owner THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip owner cannot request to join their own trip';
    END IF;
END$$

CREATE TRIGGER trg_user_blocks_validate_bi
BEFORE INSERT ON user_blocks
FOR EACH ROW
BEGIN
    IF NEW.blocker_user_id = NEW.blocked_user_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A user cannot block themselves';
    END IF;
END$$

CREATE TRIGGER trg_user_blocks_validate_bu
BEFORE UPDATE ON user_blocks
FOR EACH ROW
BEGIN
    IF NEW.blocker_user_id = NEW.blocked_user_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A user cannot block themselves';
    END IF;
END$$

CREATE TRIGGER trg_connection_requests_audit_ai
AFTER INSERT ON connection_requests
FOR EACH ROW
BEGIN
    INSERT INTO activity_logs (actor_user_id, event_type, entity_type, entity_id, details)
    VALUES (
        NEW.requester_user_id,
        'connection_request_created',
        'connection_request',
        NEW.request_id,
        JSON_OBJECT('trip_id', NEW.trip_id)
    );
END$$

CREATE TRIGGER trg_connection_requests_audit_au
AFTER UPDATE ON connection_requests
FOR EACH ROW
BEGIN
    IF NEW.request_status <> OLD.request_status THEN
        INSERT INTO activity_logs (actor_user_id, event_type, entity_type, entity_id, details)
        VALUES (
            NULL,
            'connection_request_status_changed',
            'connection_request',
            NEW.request_id,
            JSON_OBJECT(
                'trip_id', NEW.trip_id,
                'previous_status', OLD.request_status,
                'new_status', NEW.request_status
            )
        );
    END IF;
END$$

DELIMITER ;


-- ============================================================
-- Source: database/init/04_views.sql
-- ============================================================

USE travel_companion;

CREATE OR REPLACE VIEW v_public_active_profiles AS
SELECT user_id, full_name, account_status, created_at
FROM users
WHERE account_status = 'active';

CREATE OR REPLACE VIEW v_open_trip_summary AS
SELECT
    t.trip_id,
    t.owner_user_id,
    u.full_name AS owner_name,
    origin.city AS origin_city,
    destination.city AS destination_city,
    t.departure_at,
    t.seats_available,
    COUNT(ts.trip_stop_id) AS route_stop_count
FROM trips AS t
JOIN users AS u ON u.user_id = t.owner_user_id
JOIN locations AS origin ON origin.location_id = t.origin_location_id
JOIN locations AS destination ON destination.location_id = t.destination_location_id
LEFT JOIN trip_stops AS ts ON ts.trip_id = t.trip_id
WHERE t.trip_status = 'open'
GROUP BY
    t.trip_id, t.owner_user_id, u.full_name,
    origin.city, destination.city, t.departure_at, t.seats_available;

CREATE OR REPLACE VIEW v_connection_request_summary AS
SELECT
    cr.request_id,
    cr.trip_id,
    owner.user_id AS trip_owner_user_id,
    owner.full_name AS trip_owner_name,
    cr.requester_user_id,
    requester.full_name AS requester_name,
    cr.request_status,
    cr.message,
    cr.created_at,
    cr.responded_at
FROM connection_requests AS cr
JOIN trips AS t ON t.trip_id = cr.trip_id
JOIN users AS owner ON owner.user_id = t.owner_user_id
JOIN users AS requester ON requester.user_id = cr.requester_user_id;


-- ============================================================
-- Source: database/init/05_roles_and_grants.sql
-- ============================================================

USE travel_companion;

CREATE ROLE IF NOT EXISTS 'travel_readonly';
CREATE ROLE IF NOT EXISTS 'travel_trip_manager';
CREATE ROLE IF NOT EXISTS 'travel_app_role';

GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_readonly';
GRANT SELECT ON travel_companion.v_open_trip_summary TO 'travel_readonly';
GRANT SELECT ON travel_companion.v_connection_request_summary TO 'travel_readonly';

GRANT SELECT, INSERT, UPDATE ON travel_companion.trips TO 'travel_trip_manager';
GRANT SELECT, INSERT, UPDATE ON travel_companion.trip_stops TO 'travel_trip_manager';
GRANT SELECT, INSERT, UPDATE ON travel_companion.connection_requests TO 'travel_trip_manager';
GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_trip_manager';

-- The Compose/CI MYSQL_USER account is created before initialization.
-- Remove its broad bootstrap database grants, then give it only this role.
GRANT SELECT, INSERT, UPDATE ON travel_companion.users TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_profiles TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.locations TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trips TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_stops TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_route_geometry TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.travel_preferences TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.connection_requests TO 'travel_app_role';
GRANT SELECT, INSERT, DELETE ON travel_companion.user_blocks TO 'travel_app_role';
GRANT SELECT ON travel_companion.activity_logs TO 'travel_app_role';
GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_app_role';
GRANT SELECT ON travel_companion.v_open_trip_summary TO 'travel_app_role';
GRANT SELECT ON travel_companion.v_connection_request_summary TO 'travel_app_role';

REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'travel_app'@'%';
GRANT travel_app_role TO 'travel_app'@'%';
SET DEFAULT ROLE travel_app_role TO 'travel_app'@'%';

-- Demonstrate GRANT/REVOKE on the academic trip-manager role.
GRANT SELECT ON travel_companion.users TO 'travel_trip_manager';
REVOKE SELECT ON travel_companion.users FROM 'travel_trip_manager';


-- ============================================================
-- Source: database/init/06_performance_indexes.sql
-- ============================================================

USE travel_companion;
CREATE INDEX idx_activity_actor_created ON activity_logs (actor_user_id, created_at);



-- ============================================================
-- ============================================================
-- Source: database/migrations/20261208_dhaka_rides_and_profiles.sql
-- ============================================================

-- Safe, additive and repeatable migration. Never drops or recreates existing user data.
USE travel_companion;
CREATE ROLE IF NOT EXISTS 'travel_app_role';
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
 CONSTRAINT fk_user_profiles_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;
DELIMITER //
DROP PROCEDURE IF EXISTS migrate_dhaka_ride_profile_v1//
CREATE PROCEDURE migrate_dhaka_ride_profile_v1()
BEGIN
 IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='vehicle_mode') THEN
  ALTER TABLE trips ADD COLUMN vehicle_mode ENUM('rickshaw','auto_rickshaw','car','bus','bike') NOT NULL DEFAULT 'car';
 END IF;
 IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='offering_own_vehicle') THEN
  ALTER TABLE trips ADD COLUMN offering_own_vehicle BOOLEAN NOT NULL DEFAULT FALSE;
 END IF;
 IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='fare_type') THEN
  ALTER TABLE trips ADD COLUMN fare_type ENUM('free','paid') NOT NULL DEFAULT 'free';
 END IF;
 IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='fare_total_paisa') THEN
  ALTER TABLE trips ADD COLUMN fare_total_paisa BIGINT UNSIGNED NOT NULL DEFAULT 0;
 END IF;
 IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='owner_share_percent') THEN
  ALTER TABLE trips ADD COLUMN owner_share_percent DECIMAL(5,2) NULL;
 END IF;
 IF NOT EXISTS (SELECT 1 FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND table_name='trips' AND constraint_name='chk_trip_fare_consistency') THEN
  ALTER TABLE trips ADD CONSTRAINT chk_trip_fare_consistency CHECK (
   (fare_type='free' AND fare_total_paisa=0 AND owner_share_percent IS NULL)
   OR (fare_type='paid' AND fare_total_paisa BETWEEN 1 AND 100000000 AND owner_share_percent IS NOT NULL AND owner_share_percent BETWEEN 0 AND 100)
  );
 END IF;
 IF NOT EXISTS (SELECT 1 FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND table_name='trips' AND constraint_name='chk_trip_vehicle_ownership') THEN
  ALTER TABLE trips ADD CONSTRAINT chk_trip_vehicle_ownership CHECK (
   vehicle_mode NOT IN ('rickshaw','bus') OR offering_own_vehicle=FALSE
  );
 END IF;
END//
CALL migrate_dhaka_ride_profile_v1()//
DROP PROCEDURE migrate_dhaka_ride_profile_v1//
DELIMITER ;
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_profiles TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.trips TO 'travel_app_role';


-- ============================================================
-- Source: database/migrations/20261209_trip_history_account_lifecycle.sql
-- ============================================================

USE travel_companion;
CREATE TABLE IF NOT EXISTS trip_participants (
 trip_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 participant_role ENUM('owner','passenger') NOT NULL,
 joined_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 confirmed_at DATETIME NULL,
 participant_status ENUM('active','withdrawn') NOT NULL DEFAULT 'active',
 withdrawn_at DATETIME NULL,
 PRIMARY KEY (trip_id,user_id),
 CONSTRAINT fk_trip_participants_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_trip_participants_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 INDEX idx_trip_participants_user (user_id,trip_id),
 INDEX idx_trip_participants_confirmation (trip_id,confirmed_at)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS user_trip_history (
 user_id BIGINT UNSIGNED NOT NULL,
 trip_id BIGINT UNSIGNED NOT NULL,
 saved_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (user_id,trip_id),
 CONSTRAINT fk_user_trip_history_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_user_trip_history_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 INDEX idx_user_trip_history_trip (trip_id)
) ENGINE=InnoDB;
INSERT IGNORE INTO trip_participants (trip_id,user_id,participant_role) SELECT trip_id,owner_user_id,'owner' FROM trips;
INSERT IGNORE INTO user_trip_history (user_id,trip_id) SELECT owner_user_id,trip_id FROM trips;
INSERT IGNORE INTO trip_participants (trip_id,user_id,participant_role) SELECT trip_id,requester_user_id,'passenger' FROM connection_requests WHERE request_status='accepted';
INSERT IGNORE INTO user_trip_history (user_id,trip_id) SELECT requester_user_id,trip_id FROM connection_requests WHERE request_status='accepted';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_participants TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_trip_history TO 'travel_app_role';


-- Source: database/migrations/20261210_saved_locations.sql
-- ============================================================

USE travel_companion;

CREATE TABLE IF NOT EXISTS saved_locations (
    saved_location_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id BIGINT UNSIGNED NOT NULL,
    location_id BIGINT UNSIGNED NOT NULL,
    category ENUM('home','university','office','custom') NOT NULL,
    custom_name VARCHAR(60) NULL,
    preset_key VARCHAR(16) GENERATED ALWAYS AS (
        CASE WHEN category='custom' THEN NULL ELSE category END
    ) STORED,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (saved_location_id),
    CONSTRAINT fk_saved_locations_user FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_saved_locations_location FOREIGN KEY (location_id)
        REFERENCES locations(location_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE KEY uq_saved_locations_preset (user_id,preset_key),
    UNIQUE KEY uq_saved_locations_custom_name (user_id,custom_name),
    INDEX idx_saved_locations_user (user_id,category),
    INDEX idx_saved_locations_location (location_id)
) ENGINE=InnoDB;

GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.saved_locations TO 'travel_app_role';



-- ============================================================
-- Source: database/migrations/20261211_trip_delete_privilege.sql
-- ============================================================

-- Add only the privilege required for owner-authorized trip deletion.
-- The Flask route verifies ownership and blocks deletion after a passenger joins.
USE travel_companion;
GRANT DELETE ON travel_companion.trips TO 'travel_app_role';


-- ============================================================
-- Source: database/migrations/20261212_trip_listing_ttl.sql
-- ============================================================

USE travel_companion;
DELIMITER $$
DROP PROCEDURE IF EXISTS migrate_trip_listing_ttl$$
CREATE PROCEDURE migrate_trip_listing_ttl()
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='listing_active'
  ) THEN
    ALTER TABLE trips ADD COLUMN listing_active TINYINT(1) NOT NULL DEFAULT 1;
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='active_until'
  ) THEN
    ALTER TABLE trips ADD COLUMN active_until DATETIME NULL;
  END IF;
  UPDATE trips
  SET active_until=DATE_ADD(created_at, INTERVAL 1 HOUR),
      listing_active=CASE
        WHEN trip_status IN ('open','full')
         AND DATE_ADD(created_at, INTERVAL 1 HOUR)>CURRENT_TIMESTAMP THEN 1
        ELSE 0
      END
  WHERE active_until IS NULL;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.statistics
    WHERE table_schema=DATABASE() AND table_name='trips' AND index_name='idx_trip_listing_expiry'
  ) THEN
    ALTER TABLE trips ADD INDEX idx_trip_listing_expiry (listing_active,active_until,trip_status);
  END IF;
END$$
CALL migrate_trip_listing_ttl()$$
DROP PROCEDURE migrate_trip_listing_ttl$$
DELIMITER ;


-- Source: database/migrations/20261213_public_trip_replacement.sql
-- ============================================================

USE travel_companion;

-- Keep the route a passenger used to qualify for the shared trip.
DELIMITER $$
DROP PROCEDURE IF EXISTS migrate_trip_replacement_source_route$$
CREATE PROCEDURE migrate_trip_replacement_source_route()
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trip_participants' AND column_name='source_trip_id'
  ) THEN
    ALTER TABLE trip_participants ADD COLUMN source_trip_id BIGINT UNSIGNED NULL;
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.table_constraints
    WHERE constraint_schema=DATABASE() AND table_name='trip_participants'
      AND constraint_name='fk_trip_participant_source_trip'
  ) THEN
    ALTER TABLE trip_participants
      ADD CONSTRAINT fk_trip_participant_source_trip
      FOREIGN KEY (source_trip_id) REFERENCES trips(trip_id)
      ON UPDATE CASCADE ON DELETE SET NULL;
  END IF;
END$$
CALL migrate_trip_replacement_source_route()$$
DROP PROCEDURE migrate_trip_replacement_source_route$$
DELIMITER ;

CREATE TABLE IF NOT EXISTS trip_replacement_offers (
  offer_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  trip_id BIGINT UNSIGNED NOT NULL,
  passenger_user_id BIGINT UNSIGNED NOT NULL,
  source_trip_id BIGINT UNSIGNED NULL,
  response_status ENUM('pending','opt_in','opt_out','selected','not_selected','incompatible') NOT NULL DEFAULT 'pending',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  responded_at DATETIME NULL,
  PRIMARY KEY (offer_id),
  CONSTRAINT uq_trip_replacement_passenger UNIQUE (trip_id,passenger_user_id),
  CONSTRAINT fk_replacement_offer_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_replacement_offer_user FOREIGN KEY (passenger_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_replacement_offer_source FOREIGN KEY (source_trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_replacement_offer_pending (trip_id,response_status),
  INDEX idx_replacement_offer_user (passenger_user_id,response_status,created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_notifications (
  notification_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  trip_id BIGINT UNSIGNED NULL,
  notification_type VARCHAR(40) NOT NULL,
  title VARCHAR(120) NOT NULL,
  message VARCHAR(500) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  read_at DATETIME NULL,
  PRIMARY KEY (notification_id),
  CONSTRAINT fk_user_notifications_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_user_notifications_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_user_notifications_inbox (user_id,read_at,created_at)
) ENGINE=InnoDB;

GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_replacement_offers TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_notifications TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.trip_participants TO 'travel_app_role';




-- ============================================================
-- Source: database/migrations/20261211_trip_delete_privilege.sql
-- ============================================================

-- Add only the privilege required for owner-authorized trip deletion.
-- The Flask route verifies ownership and blocks deletion after a passenger joins.
USE travel_companion;
GRANT DELETE ON travel_companion.trips TO 'travel_app_role';


-- ============================================================
-- Source: database/migrations/20261212_trip_listing_ttl.sql
-- ============================================================

USE travel_companion;
DELIMITER $$
DROP PROCEDURE IF EXISTS migrate_trip_listing_ttl$$
CREATE PROCEDURE migrate_trip_listing_ttl()
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='listing_active'
  ) THEN
    ALTER TABLE trips ADD COLUMN listing_active TINYINT(1) NOT NULL DEFAULT 1;
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='active_until'
  ) THEN
    ALTER TABLE trips ADD COLUMN active_until DATETIME NULL;
  END IF;
  UPDATE trips
  SET active_until=DATE_ADD(created_at, INTERVAL 1 HOUR),
      listing_active=CASE
        WHEN trip_status IN ('open','full')
         AND DATE_ADD(created_at, INTERVAL 1 HOUR)>CURRENT_TIMESTAMP THEN 1
        ELSE 0
      END
  WHERE active_until IS NULL;
END$$
CALL migrate_trip_listing_ttl()$$
DROP PROCEDURE migrate_trip_listing_ttl$$
DELIMITER ;


-- ============================================================
-- Source: database/migrations/20261213_public_trip_replacement.sql
-- ============================================================

USE travel_companion;

-- Keep the route a passenger used to qualify for the shared trip.
DELIMITER $$
DROP PROCEDURE IF EXISTS migrate_trip_replacement_source_route$$
CREATE PROCEDURE migrate_trip_replacement_source_route()
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trip_participants' AND column_name='source_trip_id'
  ) THEN
    ALTER TABLE trip_participants ADD COLUMN source_trip_id BIGINT UNSIGNED NULL;
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.table_constraints
    WHERE constraint_schema=DATABASE() AND table_name='trip_participants'
      AND constraint_name='fk_trip_participant_source_trip'
  ) THEN
    ALTER TABLE trip_participants
      ADD CONSTRAINT fk_trip_participant_source_trip
      FOREIGN KEY (source_trip_id) REFERENCES trips(trip_id)
      ON UPDATE CASCADE ON DELETE SET NULL;
  END IF;
END$$
CALL migrate_trip_replacement_source_route()$$
DROP PROCEDURE migrate_trip_replacement_source_route$$
DELIMITER ;

CREATE TABLE IF NOT EXISTS trip_replacement_offers (
  offer_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  trip_id BIGINT UNSIGNED NOT NULL,
  passenger_user_id BIGINT UNSIGNED NOT NULL,
  source_trip_id BIGINT UNSIGNED NULL,
  response_status ENUM('pending','opt_in','opt_out','selected','not_selected','incompatible') NOT NULL DEFAULT 'pending',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  responded_at DATETIME NULL,
  PRIMARY KEY (offer_id),
  CONSTRAINT uq_trip_replacement_passenger UNIQUE (trip_id,passenger_user_id),
  CONSTRAINT fk_replacement_offer_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_replacement_offer_user FOREIGN KEY (passenger_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_replacement_offer_source FOREIGN KEY (source_trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_replacement_offer_pending (trip_id,response_status),
  INDEX idx_replacement_offer_user (passenger_user_id,response_status,created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_notifications (
  notification_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  trip_id BIGINT UNSIGNED NULL,
  notification_type VARCHAR(40) NOT NULL,
  title VARCHAR(120) NOT NULL,
  message VARCHAR(500) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  read_at DATETIME NULL,
  PRIMARY KEY (notification_id),
  CONSTRAINT fk_user_notifications_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_user_notifications_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_user_notifications_inbox (user_id,read_at,created_at)
) ENGINE=InnoDB;

GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_replacement_offers TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_notifications TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.trip_participants TO 'travel_app_role';



-- ============================================================
-- Source: database/migrations/20261214_atomic_trip_route_replacement.sql
-- ============================================================

USE travel_companion;
DROP TRIGGER IF EXISTS trg_trips_validate_bu;
DROP TRIGGER IF EXISTS trg_trip_stops_validate_bu;
DROP TRIGGER IF EXISTS trg_trip_stops_validate_bd;
DELIMITER $$
CREATE TRIGGER trg_trips_validate_bu
BEFORE UPDATE ON trips
FOR EACH ROW
BEGIN
    IF NEW.origin_location_id = NEW.destination_location_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip origin and destination must be different';
    END IF;
    IF NEW.trip_status = 'open' AND NEW.seats_available = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'An open trip must have at least one available seat';
    END IF;
    IF (NEW.origin_location_id <> OLD.origin_location_id
        OR NEW.destination_location_id <> OLD.destination_location_id)
       AND COALESCE(@allow_trip_route_replacement,0) <> 1 THEN
        IF EXISTS (SELECT 1 FROM trip_stops WHERE trip_id = OLD.trip_id) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Delete and recreate the trip to change endpoints after route stops exist';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_trip_stops_validate_bu
BEFORE UPDATE ON trip_stops
FOR EACH ROW
BEGIN
    DECLARE v_origin BIGINT UNSIGNED;
    DECLARE v_destination BIGINT UNSIGNED;

    IF OLD.stop_type IN ('origin', 'destination')
       AND (NEW.stop_type <> OLD.stop_type OR NEW.trip_id <> OLD.trip_id)
       AND COALESCE(@allow_trip_route_replacement,0) <> 1 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A route endpoint stop cannot be retyped or moved to another trip';
    END IF;

    SELECT origin_location_id, destination_location_id
      INTO v_origin, v_destination
      FROM trips
     WHERE trip_id = NEW.trip_id;

    IF v_origin IS NULL OR v_destination IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip route endpoints could not be found';
    END IF;

    IF NEW.stop_type = 'origin' THEN
        IF NEW.stop_order <> 1 OR NEW.location_id <> v_origin THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Origin stop must be first and match the trip origin';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'origin'
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip can have only one origin stop';
        END IF;
    ELSEIF NEW.stop_type = 'destination' THEN
        IF NEW.stop_order <= 1 OR NEW.location_id <> v_destination THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Destination stop must match the trip destination and follow the origin';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'destination'
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A trip can have only one destination stop';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'intermediate'
               AND stop_order >= NEW.stop_order
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Destination must be after every intermediate stop';
        END IF;
    ELSE
        IF NEW.stop_order <= 1 OR NEW.location_id IN (v_origin, v_destination) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Intermediate stops must be after the origin and cannot repeat endpoints';
        END IF;
        IF EXISTS (
            SELECT 1 FROM trip_stops
             WHERE trip_id = NEW.trip_id AND stop_type = 'destination'
               AND stop_order <= NEW.stop_order
               AND trip_stop_id <> NEW.trip_stop_id
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Intermediate stops must be before the destination';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_trip_stops_validate_bd
BEFORE DELETE ON trip_stops
FOR EACH ROW
BEGIN
    IF OLD.stop_type IN ('origin', 'destination')
       AND COALESCE(@allow_trip_route_replacement,0) <> 1 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A route endpoint stop cannot be deleted individually';
    END IF;
END$$
DELIMITER ;


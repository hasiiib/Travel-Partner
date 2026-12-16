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

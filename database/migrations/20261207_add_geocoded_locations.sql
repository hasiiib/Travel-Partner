-- Apply once to a database created before geocoded location support.
USE travel_companion;

ALTER TABLE locations
 ADD COLUMN display_name VARCHAR(255) NULL,
 ADD COLUMN latitude DECIMAL(10,7) NULL,
 ADD COLUMN longitude DECIMAL(10,7) NULL,
 ADD COLUMN provider VARCHAR(30) NULL,
 ADD COLUMN provider_place_id VARCHAR(128) NULL,
 ADD UNIQUE KEY uq_locations_provider_place (provider, provider_place_id),
 ADD CONSTRAINT chk_location_coordinates CHECK (
   (latitude IS NULL AND longitude IS NULL) OR
   (latitude IS NOT NULL AND longitude IS NOT NULL)
 );

GRANT SELECT, INSERT, UPDATE
ON travel_companion.locations TO 'travel_app_role';

USE travel_companion;

-- Listing expiry is separate from journey completion. Keep trip/history rows.
ALTER TABLE trips
  ADD COLUMN listing_active TINYINT(1) NOT NULL DEFAULT 1,
  ADD COLUMN active_until DATETIME NULL;

-- Existing listings retain a deterministic one-hour lifetime from creation.
UPDATE trips
SET active_until = DATE_ADD(created_at, INTERVAL 1 HOUR),
    listing_active = CASE
      WHEN trip_status IN ('open','full')
       AND DATE_ADD(created_at, INTERVAL 1 HOUR) > CURRENT_TIMESTAMP THEN 1
      ELSE 0
    END;

ALTER TABLE trips
  MODIFY COLUMN active_until DATETIME NOT NULL,
  ADD CONSTRAINT chk_trip_listing_active CHECK (listing_active IN (0,1)),
  ADD INDEX idx_trip_listing_expiry (listing_active,active_until,trip_status);

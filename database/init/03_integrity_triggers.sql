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
    IF (NEW.origin_location_id <> OLD.origin_location_id
        OR NEW.destination_location_id <> OLD.destination_location_id)
       AND COALESCE(@allow_trip_route_replacement,0) <> 1 THEN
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

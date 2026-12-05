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

INSERT IGNORE INTO connection_requests (request_id,trip_id,requester_user_id,recipient_user_id,request_status,message,created_at) VALUES
(1,1,2,1,'pending','I am travelling along part of your route.','2026-12-01 10:00:00'),
(2,2,1,2,'accepted','Can we coordinate the trip?','2026-12-01 11:00:00'),
(3,3,4,3,'declined','Looking for a travel companion.','2026-12-02 09:00:00'),
(4,4,5,4,'pending','Would like to join your route.','2026-12-02 10:00:00'),
(5,5,3,5,'cancelled','Plans changed.','2026-12-02 11:00:00'),
(6,6,1,6,'pending','Are you accepting companions?','2026-12-03 08:00:00'),
(7,7,8,7,'accepted','Interested in sharing the journey.','2026-12-03 09:00:00'),
(8,8,9,8,'pending','Please let me know your plan.','2026-12-03 10:00:00'),
(9,9,10,9,'declined','Can I travel with you?','2026-12-03 11:00:00'),
(10,10,11,10,'pending','I have a similar destination.','2026-12-04 08:00:00'),
(11,11,12,11,'accepted','Can we coordinate departure?','2026-12-04 09:00:00'),
(12,12,13,12,'pending','I would like to connect.','2026-12-04 10:00:00'),
(13,13,14,13,'cancelled','I cannot make this trip.','2026-12-04 11:00:00'),
(14,14,15,14,'pending','Is there a seat available?','2026-12-05 08:00:00'),
(15,15,1,15,'declined','Interested in joining.','2026-12-05 09:00:00');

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

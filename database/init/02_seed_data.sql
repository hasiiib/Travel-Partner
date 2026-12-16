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

-- Fifteen real places inside Dhaka city (coordinates from OpenStreetMap).
INSERT IGNORE INTO locations (location_id,city,region,country,display_name,latitude,longitude,provider) VALUES
(1,'Uttara Sector 10','Dhaka North','Bangladesh','Sector 10, Uttara, Dhaka',23.8823380,90.3893750,'seed'),
(2,'Farmgate','Dhaka North','Bangladesh','Farmgate, Tejgaon, Dhaka',23.7581470,90.3896470,'seed'),
(3,'Motijheel','Dhaka South','Bangladesh','Motijheel C/A, Dhaka',23.7272600,90.4211960,'seed'),
(4,'Banani','Dhaka North','Bangladesh','Banani, Dhaka',23.7903210,90.4076960,'seed'),
(5,'United International University','Dhaka North','Bangladesh','UIU, Madani Avenue, Satarkul, Dhaka',23.7989020,90.4496000,'seed'),
(6,'Dhanmondi','Dhaka South','Bangladesh','Dhanmondi, Dhaka',23.7479120,90.3745870,'seed'),
(7,'Mohammadpur','Dhaka North','Bangladesh','Mohammadpur, Dhaka',23.7593890,90.3663250,'seed'),
(8,'Azimpur','Dhaka South','Bangladesh','Azimpur, Dhaka',23.7252950,90.3834640,'seed'),
(9,'Mirpur 10','Dhaka North','Bangladesh','Mirpur 10 Circle, Dhaka',23.8104070,90.3714630,'seed'),
(10,'Kuril','Dhaka North','Bangladesh','Kuril Bishwa Road, Dhaka',23.8181380,90.4221290,'seed'),
(11,'Shahjalal Airport','Dhaka North','Bangladesh','Hazrat Shahjalal International Airport, Dhaka',23.8431440,90.4053030,'seed'),
(12,'Shyamoli','Dhaka North','Bangladesh','Shyamoli, Dhaka',23.7743950,90.3654280,'seed'),
(13,'Karwan Bazar','Dhaka North','Bangladesh','Karwan Bazar, Dhaka',23.7509000,90.3935000,'seed'),
(14,'Agargaon','Dhaka North','Bangladesh','Agargaon, Dhaka',23.7815970,90.3762320,'seed'),
(15,'Gulshan 1','Dhaka North','Bangladesh','Gulshan 1 Circle, Dhaka',23.7799830,90.4153560,'seed');

INSERT IGNORE INTO trips (trip_id,owner_user_id,origin_location_id,destination_location_id,departure_at,seats_available,trip_status,notes) VALUES
(1,1,1,3,'2027-01-10 08:00:00',2,'open','Office commute down Airport Road; can drop at Banani or Farmgate.'),
(2,2,1,2,'2027-01-10 08:30:00',1,'open','Morning ride to Farmgate through Banani.'),
(3,3,1,4,'2027-01-11 07:00:00',2,'open','Early ride to Banani via the Airport.'),
(4,4,1,5,'2027-01-12 08:00:00',1,'open','Going to UIU for the 9:30 class, via Kuril.'),
(5,5,1,13,'2027-01-13 09:00:00',2,'open','Uttara to Karwan Bazar through Banani.'),
(6,6,2,3,'2027-01-14 08:00:00',1,'open','Farmgate to Motijheel office area.'),
(7,7,6,12,'2027-01-15 09:00:00',2,'open','Dhanmondi to Shyamoli on Mirpur Road.'),
(8,8,7,8,'2027-01-16 10:00:00',1,'open','Mohammadpur to Azimpur.'),
(9,9,9,6,'2027-01-17 07:30:00',2,'open','Mirpur 10 to Dhanmondi via Shyamoli.'),
(10,10,10,5,'2027-01-18 08:00:00',1,'open','Short hop from Kuril to UIU.'),
(11,11,11,1,'2027-01-19 08:00:00',1,'open','Airport to Uttara Sector 10.'),
(12,12,12,9,'2027-01-20 18:00:00',2,'open','Evening ride home to Mirpur 10.'),
(13,13,13,2,'2027-01-21 11:00:00',1,'open','Karwan Bazar to Farmgate.'),
(14,14,14,3,'2027-01-22 07:00:00',2,'open','Agargaon to Motijheel via Farmgate.'),
(15,15,15,2,'2027-01-23 08:00:00',1,'open','Gulshan 1 to Farmgate.');

INSERT IGNORE INTO trip_stops (trip_stop_id,trip_id,location_id,stop_order,stop_type,estimated_arrival) VALUES
(1,1,1,1,'origin','2027-01-10 08:00:00'),(2,1,4,2,'intermediate','2027-01-10 08:35:00'),(3,1,2,3,'intermediate','2027-01-10 09:05:00'),(4,1,3,4,'destination','2027-01-10 09:30:00'),
(5,2,1,1,'origin','2027-01-10 08:30:00'),(6,2,4,2,'intermediate','2027-01-10 09:05:00'),(7,2,2,3,'destination','2027-01-10 09:35:00'),
(8,3,1,1,'origin','2027-01-11 07:00:00'),(9,3,11,2,'intermediate','2027-01-11 07:15:00'),(10,3,4,3,'destination','2027-01-11 07:45:00'),
(11,4,1,1,'origin','2027-01-12 08:00:00'),(12,4,10,2,'intermediate','2027-01-12 08:30:00'),(13,4,5,3,'destination','2027-01-12 08:50:00'),
(14,5,1,1,'origin','2027-01-13 09:00:00'),(15,5,4,2,'intermediate','2027-01-13 09:35:00'),(16,5,13,3,'destination','2027-01-13 10:05:00'),
(17,6,2,1,'origin','2027-01-14 08:00:00'),(18,6,13,2,'intermediate','2027-01-14 08:10:00'),(19,6,3,3,'destination','2027-01-14 08:35:00'),
(20,7,6,1,'origin','2027-01-15 09:00:00'),(21,7,12,2,'destination','2027-01-15 09:25:00'),
(22,8,7,1,'origin','2027-01-16 10:00:00'),(23,8,8,2,'destination','2027-01-16 10:30:00'),
(24,9,9,1,'origin','2027-01-17 07:30:00'),(25,9,12,2,'intermediate','2027-01-17 07:50:00'),(26,9,6,3,'destination','2027-01-17 08:15:00'),
(27,10,10,1,'origin','2027-01-18 08:00:00'),(28,10,5,2,'destination','2027-01-18 08:15:00'),
(29,11,11,1,'origin','2027-01-19 08:00:00'),(30,11,1,2,'destination','2027-01-19 08:20:00'),
(31,12,12,1,'origin','2027-01-20 18:00:00'),(32,12,9,2,'destination','2027-01-20 18:30:00'),
(33,13,13,1,'origin','2027-01-21 11:00:00'),(34,13,2,2,'destination','2027-01-21 11:10:00'),
(35,14,14,1,'origin','2027-01-22 07:00:00'),(36,14,2,2,'intermediate','2027-01-22 07:15:00'),(37,14,3,3,'destination','2027-01-22 07:45:00'),
(38,15,15,1,'origin','2027-01-23 08:00:00'),(39,15,2,2,'destination','2027-01-23 08:30:00');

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

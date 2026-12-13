USE busgo;

INSERT INTO cities(city_name) VALUES
('Lahore'),('Islamabad'),('Rawalpindi'),('Faisalabad'),('Multan'),
('Peshawar'),('Karachi'),('Sialkot');

INSERT INTO buses(bus_name,bus_number,bus_type,total_seats) VALUES
('Skyline Executive','LEA-1001','Business Class',24),
('RoadMaster Express','LEA-1002','Luxury',32),
('CityLink Premium','LEA-1003','Standard',40);

INSERT INTO seats(bus_id,seat_number)
SELECT b.bus_id, LPAD(n.n,2,'0')
FROM buses b
JOIN (
 SELECT 1 n UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5
 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9 UNION SELECT 10
 UNION SELECT 11 UNION SELECT 12 UNION SELECT 13 UNION SELECT 14 UNION SELECT 15
 UNION SELECT 16 UNION SELECT 17 UNION SELECT 18 UNION SELECT 19 UNION SELECT 20
 UNION SELECT 21 UNION SELECT 22 UNION SELECT 23 UNION SELECT 24 UNION SELECT 25
 UNION SELECT 26 UNION SELECT 27 UNION SELECT 28 UNION SELECT 29 UNION SELECT 30
 UNION SELECT 31 UNION SELECT 32 UNION SELECT 33 UNION SELECT 34 UNION SELECT 35
 UNION SELECT 36 UNION SELECT 37 UNION SELECT 38 UNION SELECT 39 UNION SELECT 40
) n ON n.n <= b.total_seats;

INSERT INTO routes(source_city_id,destination_city_id,distance_km)
SELECT a.city_id,z.city_id,375 FROM cities a,cities z
WHERE a.city_name='Lahore' AND z.city_name='Islamabad';

INSERT INTO routes(source_city_id,destination_city_id,distance_km)
SELECT a.city_id,z.city_id,320 FROM cities a,cities z
WHERE a.city_name='Lahore' AND z.city_name='Multan';

INSERT INTO routes(source_city_id,destination_city_id,distance_km)
SELECT a.city_id,z.city_id,180 FROM cities a,cities z
WHERE a.city_name='Islamabad' AND z.city_name='Peshawar';

INSERT INTO trips(bus_id,route_id,departure_time,arrival_time,fare)
SELECT b.bus_id,r.route_id,
       DATE_ADD(CURDATE(), INTERVAL 1 DAY) + INTERVAL 8 HOUR,
       DATE_ADD(CURDATE(), INTERVAL 1 DAY) + INTERVAL 13 HOUR,
       2500
FROM buses b JOIN routes r
JOIN cities s ON s.city_id=r.source_city_id
JOIN cities d ON d.city_id=r.destination_city_id
WHERE b.bus_number='LEA-1001' AND s.city_name='Lahore' AND d.city_name='Islamabad';

INSERT INTO trips(bus_id,route_id,departure_time,arrival_time,fare)
SELECT b.bus_id,r.route_id,
       DATE_ADD(CURDATE(), INTERVAL 1 DAY) + INTERVAL 10 HOUR,
       DATE_ADD(CURDATE(), INTERVAL 1 DAY) + INTERVAL 14 HOUR,
       1900
FROM buses b JOIN routes r
JOIN cities s ON s.city_id=r.source_city_id
JOIN cities d ON d.city_id=r.destination_city_id
WHERE b.bus_number='LEA-1002' AND s.city_name='Lahore' AND d.city_name='Multan';

INSERT INTO trip_seats(trip_id,bus_id,seat_id)
SELECT t.trip_id,t.bus_id,s.seat_id
FROM trips t JOIN seats s ON s.bus_id=t.bus_id;

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app
from extensions import mysql


def main():
    with app.app_context():
        cur = mysql.connection.cursor()
        try:
            mysql.connection.begin()

            cur.execute("SELECT COUNT(*) AS n FROM users")
            cur.execute("SELECT COUNT(*) AS n FROM cities")
            cur.execute("SELECT COUNT(*) AS n FROM buses")
            cur.execute("SELECT COUNT(*) AS n FROM routes")
            cur.execute("SELECT COUNT(*) AS n FROM trips")

            cur.execute("""
                INSERT IGNORE INTO destinations(city_name,country,description,image,is_active)
                VALUES
                ('Lahore','Pakistan','A historic city of gardens, food and culture.',NULL,1),
                ('Islamabad','Pakistan','A peaceful capital surrounded by beautiful hills.',NULL,1),
                ('Karachi','Pakistan','Pakistan''s energetic coastline and commercial hub.',NULL,1),
                ('Murree','Pakistan','A cool mountain escape in the foothills.',NULL,1),
                ('Multan','Pakistan','The historic city of saints and centuries-old bazaars.',NULL,1),
                ('Peshawar','Pakistan','A vibrant cultural gateway in the north-west.',NULL,1)
            """)

            cur.execute("""
                INSERT INTO trips(bus_id,route_id,departure_time,arrival_time,fare,status)
                SELECT b.bus_id,r.route_id,
                       DATE_ADD(DATE_ADD(CURDATE(), INTERVAL 1 DAY), INTERVAL 8 HOUR),
                       DATE_ADD(DATE_ADD(CURDATE(), INTERVAL 1 DAY), INTERVAL 13 HOUR),
                       2500,'scheduled'
                FROM buses b JOIN routes r
                JOIN cities s ON s.city_id=r.source_city_id
                JOIN cities d ON d.city_id=r.destination_city_id
                WHERE b.bus_number='LEA-1001'
                  AND s.city_name='Lahore'
                  AND d.city_name='Islamabad'
                  AND NOT EXISTS (
                    SELECT 1 FROM trips t
                    WHERE t.bus_id=b.bus_id AND t.route_id=r.route_id
                      AND DATE(t.departure_time)=DATE_ADD(CURDATE(), INTERVAL 1 DAY)
                      AND HOUR(t.departure_time)=8
                  )
            """)

            cur.execute("""
                INSERT INTO trips(bus_id,route_id,departure_time,arrival_time,fare,status)
                SELECT b.bus_id,r.route_id,
                       DATE_ADD(DATE_ADD(CURDATE(), INTERVAL 1 DAY), INTERVAL 10 HOUR),
                       DATE_ADD(DATE_ADD(CURDATE(), INTERVAL 1 DAY), INTERVAL 14 HOUR),
                       1900,'scheduled'
                FROM buses b JOIN routes r
                JOIN cities s ON s.city_id=r.source_city_id
                JOIN cities d ON d.city_id=r.destination_city_id
                WHERE b.bus_number='LEA-1002'
                  AND s.city_name='Lahore'
                  AND d.city_name='Multan'
                  AND NOT EXISTS (
                    SELECT 1 FROM trips t
                    WHERE t.bus_id=b.bus_id AND t.route_id=r.route_id
                      AND DATE(t.departure_time)=DATE_ADD(CURDATE(), INTERVAL 1 DAY)
                      AND HOUR(t.departure_time)=10
                  )
            """)

            cur.execute("""
                INSERT INTO trips(bus_id,route_id,departure_time,arrival_time,fare,status)
                SELECT b.bus_id,r.route_id,
                       DATE_ADD(DATE_ADD(CURDATE(), INTERVAL 1 DAY), INTERVAL 9 HOUR),
                       DATE_ADD(DATE_ADD(CURDATE(), INTERVAL 1 DAY), INTERVAL 12 HOUR),
                       1600,'scheduled'
                FROM buses b JOIN routes r
                JOIN cities s ON s.city_id=r.source_city_id
                JOIN cities d ON d.city_id=r.destination_city_id
                WHERE b.bus_number='LEA-1001'
                  AND s.city_name='Islamabad'
                  AND d.city_name='Peshawar'
                  AND NOT EXISTS (
                    SELECT 1 FROM trips t
                    WHERE t.bus_id=b.bus_id AND t.route_id=r.route_id
                      AND DATE(t.departure_time)=DATE_ADD(CURDATE(), INTERVAL 1 DAY)
                      AND HOUR(t.departure_time)=9
                  )
            """)

            cur.execute("""
                INSERT IGNORE INTO trip_seats(trip_id,bus_id,seat_id)
                SELECT t.trip_id,t.bus_id,s.seat_id
                FROM trips t JOIN seats s ON s.bus_id=t.bus_id
                WHERE t.departure_time>=NOW()
            """)

            mysql.connection.commit()
            cur.execute("SELECT COUNT(*) AS n FROM destinations")
            destinations = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM trips WHERE departure_time>=NOW()")
            future_trips = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM trip_seats ts JOIN trips t ON t.trip_id=ts.trip_id WHERE t.departure_time>=NOW()")
            future_seats = cur.fetchone()["n"]
            print(f"Database repair complete: {destinations} destinations, {future_trips} future trips, {future_seats} future seats.")
        except Exception as exc:
            mysql.connection.rollback()
            print(f"Database repair failed: {exc}")
            raise
        finally:
            cur.close()


if __name__ == "__main__":
    main()

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from functools import wraps
from extensions import mysql

admin_bp = Blueprint("admin", __name__)

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            flash("Administrator access required.", "danger")
            return redirect(url_for("home"))
        return fn(*args, **kwargs)
    return wrapped

@admin_bp.route("/")
@admin_required
def dashboard():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) AS n FROM users WHERE role='customer'")
    customers = cur.fetchone()["n"]
    cur.execute("SELECT COUNT(*) AS n FROM buses")
    buses = cur.fetchone()["n"]
    cur.execute("SELECT COUNT(*) AS n FROM trips")
    trips = cur.fetchone()["n"]
    cur.execute("SELECT COUNT(*) AS n FROM bookings")
    bookings = cur.fetchone()["n"]
    cur.execute("SELECT COALESCE(SUM(amount),0) AS revenue FROM payments WHERE payment_status='paid'")
    revenue = cur.fetchone()["revenue"]
    cur.execute("""
        SELECT c1.city_name AS source,c2.city_name AS destination,COUNT(*) AS n
        FROM bookings b JOIN trips t ON t.trip_id=b.trip_id
        JOIN routes r ON r.route_id=t.route_id
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        GROUP BY r.route_id,c1.city_name,c2.city_name ORDER BY n DESC LIMIT 5
    """)
    popular_routes = cur.fetchall()
    cur.execute("""
        SELECT b.booking_reference,b.total_amount,b.booking_status,b.booking_date,u.full_name
        FROM bookings b JOIN users u ON u.user_id=b.user_id
        ORDER BY b.booking_date DESC LIMIT 6
    """)
    recent_transactions = cur.fetchall()
    cur.close()
    return render_template("admin_dashboard.html", customers=customers, buses=buses, trips=trips, bookings=bookings, revenue=revenue, popular_routes=popular_routes, recent_transactions=recent_transactions)

@admin_bp.route("/buses", methods=["GET", "POST"])
@admin_required
def buses():
    cur = mysql.connection.cursor()
    if request.method == "POST":
        name = request.form.get("bus_name","").strip()
        number = request.form.get("bus_number","").strip()
        kind = request.form.get("bus_type","Standard")
        count = request.form.get("total_seats","")
        try:
            count = int(count)
            if not name or not number or count < 1:
                raise ValueError()
            cur.execute("INSERT INTO buses(bus_name,bus_number,bus_type,total_seats) VALUES(%s,%s,%s,%s)", (name,number,kind,count))
            bus_id = cur.lastrowid
            for i in range(1, count+1):
                cur.execute("INSERT INTO seats(bus_id,seat_number) VALUES(%s,%s)", (bus_id, f"{i:02d}"))
            mysql.connection.commit()
            flash("Bus and seats added.", "success")
        except Exception:
            mysql.connection.rollback()
            flash("Could not add bus. Check the bus number and seat count.", "danger")
        return redirect(url_for("admin.buses"))
    cur.execute("SELECT * FROM buses ORDER BY bus_id DESC")
    rows = cur.fetchall()
    cur.close()
    return render_template("admin_buses.html", buses=rows)

@admin_bp.route("/buses/<int:bus_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_bus(bus_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM buses WHERE bus_id=%s", (bus_id,))
    bus = cur.fetchone()
    if not bus:
        cur.close()
        flash("Bus not found.", "danger")
        return redirect(url_for("admin.buses"))

    if request.method == "POST":
        name = request.form.get("bus_name", "").strip()
        number = request.form.get("bus_number", "").strip()
        kind = request.form.get("bus_type", "Standard").strip()
        status = request.form.get("status", "active")
        try:
            count = int(request.form.get("total_seats", ""))
            if not name or not number or count < 1 or count > 60:
                raise ValueError()
            if status not in ("active", "inactive"):
                raise ValueError()

            cur.execute("SELECT seat_id,seat_number FROM seats WHERE bus_id=%s", (bus_id,))
            existing_seats = cur.fetchall()

            if count < len(existing_seats):
                removable = sorted(
                    existing_seats,
                    key=lambda seat: int(seat["seat_number"]) if seat["seat_number"].isdigit() else 999999
                )[count:]
                referenced_ids = []
                for seat in removable:
                    cur.execute("SELECT 1 FROM trip_seats WHERE seat_id=%s LIMIT 1", (seat["seat_id"],))
                    if cur.fetchone():
                        referenced_ids.append(seat["seat_number"])
                if referenced_ids:
                    raise ValueError("Seat reduction includes seats already used by trips.")

            cur.execute("""
                UPDATE buses
                SET bus_name=%s,bus_number=%s,bus_type=%s,total_seats=%s,status=%s
                WHERE bus_id=%s
            """, (name, number, kind, count, status, bus_id))

            cur.execute("SELECT seat_id,seat_number FROM seats WHERE bus_id=%s", (bus_id,))
            existing_seats = cur.fetchall()
            existing_numbers = {seat["seat_number"] for seat in existing_seats}

            if count < len(existing_seats):
                keep_numbers = {f"{i:02d}" for i in range(1, count + 1)}
                for seat in existing_seats:
                    if seat["seat_number"] not in keep_numbers:
                        cur.execute("DELETE FROM seats WHERE seat_id=%s", (seat["seat_id"],))

            for i in range(1, count + 1):
                seat_number = f"{i:02d}"
                if seat_number not in existing_numbers:
                    cur.execute(
                        "INSERT INTO seats(bus_id,seat_number) VALUES(%s,%s)",
                        (bus_id, seat_number)
                    )

            mysql.connection.commit()
            flash("Bus details updated.", "success")
            cur.close()
            return redirect(url_for("admin.buses"))
        except ValueError as exc:
            mysql.connection.rollback()
            flash(str(exc) if str(exc) else "Enter valid bus details and a seat count from 1 to 60.", "danger")
        except Exception:
            mysql.connection.rollback()
            flash("Could not update bus. Check the registration number.", "danger")

    cur.close()
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM buses WHERE bus_id=%s", (bus_id,))
    bus = cur.fetchone()
    cur.close()
    return render_template("admin_edit_bus.html", bus=bus)

@admin_bp.route("/users")
@admin_required
def users():
    query = request.args.get("q", "").strip()
    role = request.args.get("role", "").strip()
    cur = mysql.connection.cursor()

    sql = """
        SELECT u.user_id,u.full_name,u.email,u.phone,u.role,u.created_at,
               COUNT(DISTINCT b.booking_id) AS booking_count
        FROM users u
        LEFT JOIN bookings b ON b.user_id=u.user_id
        WHERE (u.full_name LIKE %s OR u.email LIKE %s OR u.phone LIKE %s)
    """
    params = [f"%{query}%", f"%{query}%", f"%{query}%"]
    if role in ("customer", "admin"):
        sql += " AND u.role=%s"
        params.append(role)
    sql += " GROUP BY u.user_id,u.full_name,u.email,u.phone,u.role,u.created_at ORDER BY u.created_at DESC"

    cur.execute(sql, params)
    users = cur.fetchall()
    cur.close()
    return render_template("admin_users.html", users=users, query=query, role=role)

@admin_bp.route("/users/<int:user_id>")
@admin_required
def user_detail(user_id):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT user_id,full_name,email,phone,role,created_at
        FROM users WHERE user_id=%s
    """, (user_id,))
    user = cur.fetchone()
    if not user:
        cur.close()
        flash("User not found.", "danger")
        return redirect(url_for("admin.users"))

    cur.execute("""
        SELECT b.booking_id,b.booking_reference,b.booking_date,b.total_amount,b.booking_status,
               t.departure_time,c1.city_name AS source,c2.city_name AS destination
        FROM bookings b
        JOIN trips t ON t.trip_id=b.trip_id
        JOIN routes r ON r.route_id=t.route_id
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        WHERE b.user_id=%s
        ORDER BY b.booking_date DESC
    """, (user_id,))
    bookings = cur.fetchall()
    cur.close()
    return render_template("admin_user_detail.html", user=user, bookings=bookings)

@admin_bp.route("/routes", methods=["GET", "POST"])
@admin_required
def routes():
    cur = mysql.connection.cursor()
    if request.method == "POST":
        source = request.form.get("source_city_id")
        destination = request.form.get("destination_city_id")
        distance = request.form.get("distance_km") or None
        duration = request.form.get("estimated_duration") or None
        try:
            cur.execute("""
                INSERT INTO routes(source_city_id,destination_city_id,distance_km,estimated_duration,is_active)
                VALUES(%s,%s,%s,%s,1)
            """, (source,destination,distance,duration))
            mysql.connection.commit()
            flash("Route added.", "success")
        except Exception:
            mysql.connection.rollback()
            flash("Could not add route. Check that it is unique and cities differ.", "danger")
        return redirect(url_for("admin.routes"))
    cur.execute("SELECT city_id,city_name FROM cities ORDER BY city_name")
    cities = cur.fetchall()
    cur.execute("""
        SELECT r.route_id,r.source_city_id,r.destination_city_id,c1.city_name AS source,c2.city_name AS destination,r.distance_km,
               COALESCE(r.estimated_duration,'') AS estimated_duration,r.is_active
        FROM routes r
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        ORDER BY r.route_id DESC
    """)
    rows = cur.fetchall()
    cur.close()
    return render_template("admin_routes.html", cities=cities, routes=rows)

@admin_bp.route("/buses/<int:bus_id>/toggle", methods=["POST"])
@admin_required
def toggle_bus(bus_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT status FROM buses WHERE bus_id=%s", (bus_id,))
    bus = cur.fetchone()
    if bus:
        new_status = "inactive" if bus["status"] == "active" else "active"
        cur.execute("UPDATE buses SET status=%s WHERE bus_id=%s", (new_status, bus_id))
        mysql.connection.commit()
        flash(f"Bus status changed to {new_status}.", "success")
    else:
        flash("Bus not found.", "danger")
    cur.close()
    return redirect(url_for("admin.buses"))

@admin_bp.route("/buses/<int:bus_id>/delete", methods=["POST"])
@admin_required
def delete_bus(bus_id):
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        cur.execute("SELECT 1 FROM trips WHERE bus_id=%s LIMIT 1", (bus_id,))
        if cur.fetchone():
            raise ValueError("Cannot delete a bus with existing trips.")
        cur.execute("DELETE FROM seats WHERE bus_id=%s", (bus_id,))
        cur.execute("DELETE FROM buses WHERE bus_id=%s", (bus_id,))
        mysql.connection.commit()
        flash("Bus deleted.", "success")
    except ValueError as exc:
        mysql.connection.rollback()
        flash(str(exc), "danger")
    except Exception:
        mysql.connection.rollback()
        flash("Could not delete this bus.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.buses"))

@admin_bp.route("/routes/<int:route_id>/toggle", methods=["POST"])
@admin_required
def toggle_route(route_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT is_active FROM routes WHERE route_id=%s", (route_id,))
    route = cur.fetchone()
    if route:
        new_status = 0 if route["is_active"] else 1
        cur.execute("UPDATE routes SET is_active=%s WHERE route_id=%s", (new_status, route_id))
        mysql.connection.commit()
        flash("Route status updated.", "success")
    else:
        flash("Route not found.", "danger")
    cur.close()
    return redirect(url_for("admin.routes"))

@admin_bp.route("/routes/<int:route_id>/edit", methods=["POST"])
@admin_required
def edit_route(route_id):
    source = request.form.get("source_city_id")
    destination = request.form.get("destination_city_id")
    distance = request.form.get("distance_km") or None
    duration = request.form.get("estimated_duration") or None
    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            UPDATE routes
            SET source_city_id=%s,destination_city_id=%s,distance_km=%s,estimated_duration=%s
            WHERE route_id=%s
        """, (source, destination, distance, duration, route_id))
        mysql.connection.commit()
        flash("Route updated.", "success")
    except Exception:
        mysql.connection.rollback()
        flash("Could not update route.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.routes"))

@admin_bp.route("/routes/<int:route_id>/delete", methods=["POST"])
@admin_required
def delete_route(route_id):
    cur = mysql.connection.cursor()
    try:
        cur.execute("SELECT 1 FROM trips WHERE route_id=%s LIMIT 1", (route_id,))
        if cur.fetchone():
            raise ValueError("Cannot delete a route with existing trips.")
        cur.execute("DELETE FROM routes WHERE route_id=%s", (route_id,))
        mysql.connection.commit()
        flash("Route deleted.", "success")
    except ValueError as exc:
        mysql.connection.rollback()
        flash(str(exc), "danger")
    except Exception:
        mysql.connection.rollback()
        flash("Could not delete this route.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.routes"))

@admin_bp.route("/users/create", methods=["POST"])
@admin_required
def create_user():
    from werkzeug.security import generate_password_hash
    name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "customer")
    if not name or not email or len(password) < 8 or role not in ("customer", "admin"):
        flash("Enter a name, valid email, password of at least 8 characters and a valid role.", "danger")
        return redirect(url_for("admin.users"))
    cur = mysql.connection.cursor()
    try:
        cur.execute(
            "INSERT INTO users(full_name,email,phone,password_hash,role) VALUES(%s,%s,%s,%s,%s)",
            (name, email, phone, generate_password_hash(password), role)
        )
        mysql.connection.commit()
        flash(f"{role.title()} account created.", "success")
    except Exception:
        mysql.connection.rollback()
        flash("Could not create account. The email may already exist.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.users"))

@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def change_user_role(user_id):
    role = request.form.get("role")
    if role not in ("customer", "admin"):
        flash("Invalid role.", "danger")
        return redirect(url_for("admin.users"))
    if user_id == int(current_user.id):
        flash("You cannot change your own role.", "danger")
        return redirect(url_for("admin.user_detail", user_id=user_id))
    cur = mysql.connection.cursor()
    cur.execute("UPDATE users SET role=%s WHERE user_id=%s", (role, user_id))
    mysql.connection.commit()
    cur.close()
    flash("User role updated.", "success")
    return redirect(url_for("admin.users"))

@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    if user_id == int(current_user.id):
        flash("You cannot delete your own account.", "danger")
        return redirect(url_for("admin.users"))
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        cur.execute("SELECT role FROM users WHERE user_id=%s", (user_id,))
        user = cur.fetchone()
        if not user:
            raise ValueError("User not found.")
        cur.execute("SELECT COUNT(*) AS n FROM users WHERE role='admin'")
        admin_count = cur.fetchone()["n"]
        if user["role"] == "admin" and admin_count <= 1:
            raise ValueError("Cannot delete the last admin account.")
        cur.execute("SELECT 1 FROM bookings WHERE user_id=%s LIMIT 1", (user_id,))
        if cur.fetchone():
            raise ValueError("Cannot delete a user with existing bookings.")
        cur.execute("DELETE FROM support_tickets WHERE user_id=%s", (user_id,))
        cur.execute("DELETE FROM notifications WHERE user_id=%s", (user_id,))
        cur.execute("DELETE FROM users WHERE user_id=%s", (user_id,))
        mysql.connection.commit()
        flash("User deleted.", "success")
    except ValueError as exc:
        mysql.connection.rollback()
        flash(str(exc), "danger")
    except Exception:
        mysql.connection.rollback()
        flash("Could not delete this user.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.users"))

@admin_bp.route("/trips", methods=["GET", "POST"])
@admin_required
def trips():
    cur = mysql.connection.cursor()
    if request.method == "POST":
        bus_id = request.form.get("bus_id")
        route_id = request.form.get("route_id")
        departure = request.form.get("departure_time")
        arrival = request.form.get("arrival_time")
        fare = request.form.get("fare")
        status = request.form.get("status", "scheduled")
        try:
            cur.execute("""
                INSERT INTO trips(bus_id,route_id,departure_time,arrival_time,fare,status)
                VALUES(%s,%s,%s,%s,%s,%s)
            """, (bus_id, route_id, departure, arrival, fare, status))
            trip_id = cur.lastrowid
            cur.execute("INSERT IGNORE INTO trip_seats(trip_id,bus_id,seat_id) SELECT %s,bus_id,seat_id FROM seats WHERE bus_id=%s", (trip_id, bus_id))
            mysql.connection.commit()
            flash("Trip created and seats initialized.", "success")
        except Exception:
            mysql.connection.rollback()
            flash("Could not create trip. Check times and selected records.", "danger")
        return redirect(url_for("admin.trips"))

    cur.execute("SELECT bus_id,bus_name,bus_number FROM buses WHERE status='active' ORDER BY bus_name")
    buses = cur.fetchall()
    cur.execute("""
        SELECT r.route_id,c1.city_name AS source,c2.city_name AS destination
        FROM routes r
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        WHERE r.is_active=1 ORDER BY c1.city_name,c2.city_name
    """)
    routes = cur.fetchall()
    cur.execute("""
        SELECT t.trip_id,t.departure_time,t.arrival_time,t.fare,t.status,
               b.bus_name,c1.city_name AS source,c2.city_name AS destination
        FROM trips t
        JOIN buses b ON b.bus_id=t.bus_id
        JOIN routes r ON r.route_id=t.route_id
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        ORDER BY t.departure_time DESC
    """)
    trips = cur.fetchall()
    cur.close()
    return render_template("admin_trips.html", buses=buses, routes=routes, trips=trips)

@admin_bp.route("/trips/<int:trip_id>/edit", methods=["POST"])
@admin_required
def edit_trip(trip_id):
    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            UPDATE trips SET departure_time=%s,arrival_time=%s,fare=%s,status=%s
            WHERE trip_id=%s
        """, (
            request.form.get("departure_time"),
            request.form.get("arrival_time"),
            request.form.get("fare"),
            request.form.get("status"),
            trip_id
        ))
        mysql.connection.commit()
        flash("Trip updated.", "success")
    except Exception:
        mysql.connection.rollback()
        flash("Could not update trip.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.trips"))

@admin_bp.route("/trips/<int:trip_id>/delete", methods=["POST"])
@admin_required
def delete_trip(trip_id):
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        cur.execute("SELECT 1 FROM bookings WHERE trip_id=%s LIMIT 1", (trip_id,))
        if cur.fetchone():
            raise ValueError("Cannot delete a trip with existing bookings.")
        cur.execute("DELETE FROM trip_seats WHERE trip_id=%s", (trip_id,))
        cur.execute("DELETE FROM trips WHERE trip_id=%s", (trip_id,))
        mysql.connection.commit()
        flash("Trip deleted.", "success")
    except ValueError as exc:
        mysql.connection.rollback()
        flash(str(exc), "danger")
    except Exception:
        mysql.connection.rollback()
        flash("Could not delete trip.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.trips"))

@admin_bp.route("/bookings")
@admin_required
def bookings():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT b.booking_id,b.booking_reference,b.booking_date,b.total_amount,b.booking_status,
               u.full_name,u.email,t.departure_time,
               c1.city_name AS source,c2.city_name AS destination
        FROM bookings b
        JOIN users u ON u.user_id=b.user_id
        JOIN trips t ON t.trip_id=b.trip_id
        JOIN routes r ON r.route_id=t.route_id
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        ORDER BY b.booking_date DESC
    """)
    rows = cur.fetchall()
    cur.close()
    return render_template("admin_bookings.html", bookings=rows)

@admin_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@admin_required
def cancel_booking(booking_id):
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        cur.execute("UPDATE trip_seats ts JOIN booking_seats bs ON bs.trip_seat_id=ts.trip_seat_id SET ts.seat_status='available' WHERE bs.booking_id=%s", (booking_id,))
        cur.execute("UPDATE bookings SET booking_status='cancelled' WHERE booking_id=%s", (booking_id,))
        mysql.connection.commit()
        flash("Booking cancelled and seats released.", "success")
    except Exception:
        mysql.connection.rollback()
        flash("Could not cancel booking.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.bookings"))

@admin_bp.route("/bookings/<int:booking_id>/delete", methods=["POST"])
@admin_required
def delete_booking(booking_id):
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        cur.execute("UPDATE trip_seats ts JOIN booking_seats bs ON bs.trip_seat_id=ts.trip_seat_id SET ts.seat_status='available' WHERE bs.booking_id=%s", (booking_id,))
        cur.execute("DELETE FROM payments WHERE booking_id=%s", (booking_id,))
        cur.execute("DELETE FROM booking_seats WHERE booking_id=%s", (booking_id,))
        cur.execute("DELETE FROM bookings WHERE booking_id=%s", (booking_id,))
        mysql.connection.commit()
        flash("Booking deleted.", "success")
    except Exception:
        mysql.connection.rollback()
        flash("Could not delete booking.", "danger")
    finally:
        cur.close()
    return redirect(url_for("admin.bookings"))

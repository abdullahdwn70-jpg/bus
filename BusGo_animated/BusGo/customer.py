from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import mysql
import uuid

customer_bp = Blueprint("customer", __name__)

@customer_bp.route("/dashboard")
@login_required
def dashboard():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) AS total FROM bookings WHERE user_id=%s", (current_user.id,))
    total = cur.fetchone()["total"]
    cur.execute("SELECT COUNT(*) AS n FROM bookings b JOIN trips t ON t.trip_id=b.trip_id WHERE b.user_id=%s AND b.booking_status='confirmed' AND t.departure_time>=NOW()", (current_user.id,))
    upcoming = cur.fetchone()["n"]
    cur.execute("SELECT COUNT(*) AS n FROM bookings b JOIN trips t ON t.trip_id=b.trip_id WHERE b.user_id=%s AND b.booking_status='confirmed' AND t.departure_time<NOW()", (current_user.id,))
    completed = cur.fetchone()["n"]
    cur.execute("SELECT COUNT(*) AS n FROM bookings WHERE user_id=%s AND booking_status='cancelled'", (current_user.id,))
    cancelled = cur.fetchone()["n"]
    cur.execute("""
        SELECT b.booking_reference,b.booking_status,b.total_amount,t.departure_time,
               c1.city_name AS source,c2.city_name AS destination
        FROM bookings b JOIN trips t ON t.trip_id=b.trip_id
        JOIN routes r ON r.route_id=t.route_id
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        WHERE b.user_id=%s ORDER BY b.booking_date DESC LIMIT 5
    """, (current_user.id,))
    recent = cur.fetchall()
    cur.execute("""
        SELECT sr.saved_route_id,c1.city_name AS source,c2.city_name AS destination
        FROM saved_routes sr
        JOIN cities c1 ON c1.city_id=sr.source_city_id
        JOIN cities c2 ON c2.city_id=sr.destination_city_id
        WHERE sr.user_id=%s ORDER BY sr.created_at DESC LIMIT 5
    """, (current_user.id,))
    favorites = cur.fetchall()
    cur.execute("""
        SELECT title,message,is_read,created_at
        FROM notifications WHERE user_id=%s ORDER BY created_at DESC LIMIT 5
    """, (current_user.id,))
    notifications = cur.fetchall()
    cur.execute("""
        SELECT ticket_id,subject,ticket_status,created_at
        FROM support_tickets WHERE user_id=%s ORDER BY created_at DESC LIMIT 5
    """, (current_user.id,))
    tickets = cur.fetchall()
    cur.close()
    return render_template("customer_dashboard.html", total=total, upcoming=upcoming, completed=completed, cancelled=cancelled, recent=recent, favorites=favorites, notifications=notifications, tickets=tickets)

@customer_bp.route("/search", methods=["GET", "POST"])
def search():
    results = []
    cities = []
    cur = mysql.connection.cursor()
    cur.execute("SELECT city_id,city_name FROM cities ORDER BY city_name")
    cities = cur.fetchall()
    source = request.form.get("source") if request.method == "POST" else request.args.get("source")
    destination = request.form.get("destination") if request.method == "POST" else request.args.get("destination")
    travel_date = request.form.get("travel_date") if request.method == "POST" else request.args.get("travel_date")
    if source and destination and travel_date:
        cur.execute("""
            SELECT t.trip_id,t.departure_time,t.arrival_time,t.fare,b.bus_name,b.bus_type,
                   c1.city_name AS source,c2.city_name AS destination,
                   (SELECT COUNT(*) FROM trip_seats ts WHERE ts.trip_id=t.trip_id AND ts.seat_status='available') AS available
            FROM trips t JOIN buses b ON b.bus_id=t.bus_id
            JOIN routes r ON r.route_id=t.route_id
            JOIN cities c1 ON c1.city_id=r.source_city_id
            JOIN cities c2 ON c2.city_id=r.destination_city_id
            WHERE r.source_city_id=%s AND r.destination_city_id=%s
              AND DATE(t.departure_time)=%s AND t.status='scheduled'
            ORDER BY t.departure_time
        """, (source, destination, travel_date))
        results = cur.fetchall()
    elif destination and travel_date:
        cur.execute("""
            SELECT t.trip_id,t.departure_time,t.arrival_time,t.fare,b.bus_name,b.bus_type,
                   c1.city_name AS source,c2.city_name AS destination,
                   (SELECT COUNT(*) FROM trip_seats ts WHERE ts.trip_id=t.trip_id AND ts.seat_status='available') AS available
            FROM trips t JOIN buses b ON b.bus_id=t.bus_id
            JOIN routes r ON r.route_id=t.route_id
            JOIN cities c1 ON c1.city_id=r.source_city_id
            JOIN cities c2 ON c2.city_id=r.destination_city_id
            WHERE r.destination_city_id=%s
              AND DATE(t.departure_time)=%s AND t.status='scheduled'
            ORDER BY t.departure_time
        """, (destination, travel_date))
        results = cur.fetchall()
    cur.close()
    return render_template("search.html", cities=cities, results=results)

@customer_bp.route("/trip/<int:trip_id>/seats", methods=["GET", "POST"])
@login_required
def seats(trip_id):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT t.trip_id,t.departure_time,t.fare,b.bus_name,
               c1.city_name AS source,c2.city_name AS destination
        FROM trips t JOIN buses b ON b.bus_id=t.bus_id
        JOIN routes r ON r.route_id=t.route_id
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        WHERE t.trip_id=%s AND t.status='scheduled'
    """, (trip_id,))
    trip = cur.fetchone()
    if not trip:
        cur.close()
        flash("Trip not found.", "danger")
        return redirect(url_for("customer.search"))
    cur.execute("""
        SELECT ts.trip_seat_id, s.seat_number, ts.seat_status
        FROM trip_seats ts JOIN seats s ON s.seat_id=ts.seat_id
        WHERE ts.trip_id=%s ORDER BY s.seat_number
    """, (trip_id,))
    seat_rows = cur.fetchall()
    cur.close()
    return render_template("seats.html", trip=trip, seats=seat_rows)

@customer_bp.route("/book", methods=["POST"])
@login_required
def book():
    selected = request.form.getlist("trip_seat_ids")
    trip_id = request.form.get("trip_id")
    if not selected:
        flash("Select at least one available seat.", "warning")
        return redirect(url_for("customer.seats", trip_id=trip_id))
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        placeholders = ",".join(["%s"] * len(selected))
        cur.execute(
            f"SELECT trip_seat_id,seat_status FROM trip_seats WHERE trip_id=%s AND trip_seat_id IN ({placeholders}) FOR UPDATE",
            tuple([trip_id] + selected)
        )
        locked = cur.fetchall()
        if len(locked) != len(selected) or any(x["seat_status"] != "available" for x in locked):
            raise ValueError("One or more selected seats are no longer available.")
        cur.execute("SELECT fare FROM trips WHERE trip_id=%s AND status='scheduled'", (trip_id,))
        trip = cur.fetchone()
        if not trip:
            raise ValueError("This trip is not available.")
        total = float(trip["fare"]) * len(selected)
        reference = "BG-" + uuid.uuid4().hex[:10].upper()
        cur.execute(
            "INSERT INTO bookings(booking_reference,user_id,trip_id,total_amount,booking_status) VALUES(%s,%s,%s,%s,'pending')",
            (reference, current_user.id, trip_id, total)
        )
        booking_id = cur.lastrowid
        for trip_seat_id in selected:
            cur.execute("UPDATE trip_seats SET seat_status='held' WHERE trip_seat_id=%s AND seat_status='available'", (trip_seat_id,))
            if cur.rowcount != 1:
                raise ValueError("Seat availability changed. Please try again.")
            cur.execute(
                "INSERT INTO booking_seats(booking_id,trip_seat_id,seat_price) VALUES(%s,%s,%s)",
                (booking_id, trip_seat_id, trip["fare"])
            )
        cur.execute(
            "INSERT INTO payments(booking_id,amount,payment_method,payment_status) VALUES(%s,%s,'online','pending')",
            (booking_id, total)
        )
        mysql.connection.commit()
        return redirect(url_for("payments.checkout", booking_id=booking_id))
    except Exception as exc:
        mysql.connection.rollback()
        flash(str(exc), "danger")
        return redirect(url_for("customer.seats", trip_id=trip_id))
    finally:
        cur.close()

@customer_bp.route("/bookings")
@login_required
def bookings():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT b.booking_id,b.booking_reference,b.booking_status,b.total_amount,b.booking_date,
               t.departure_time,c1.city_name AS source,c2.city_name AS destination
        FROM bookings b JOIN trips t ON t.trip_id=b.trip_id
        JOIN routes r ON r.route_id=t.route_id
        JOIN cities c1 ON c1.city_id=r.source_city_id
        JOIN cities c2 ON c2.city_id=r.destination_city_id
        WHERE b.user_id=%s ORDER BY b.booking_date DESC
    """, (current_user.id,))
    rows = cur.fetchall()
    cur.close()
    return render_template("bookings.html", bookings=rows)

@customer_bp.route("/booking/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        cur.execute("""
            SELECT booking_id,booking_status
            FROM bookings
            WHERE booking_id=%s AND user_id=%s FOR UPDATE
        """, (booking_id, current_user.id))
        booking = cur.fetchone()
        if not booking:
            raise ValueError("Booking not found.")
        if booking["booking_status"] == "cancelled":
            raise ValueError("This booking is already cancelled.")
        cur.execute("""
            UPDATE trip_seats ts
            JOIN booking_seats bs ON bs.trip_seat_id=ts.trip_seat_id
            SET ts.seat_status='available'
            WHERE bs.booking_id=%s
        """, (booking_id,))
        cur.execute("""
            UPDATE bookings SET booking_status='cancelled'
            WHERE booking_id=%s AND user_id=%s
        """, (booking_id, current_user.id))
        cur.execute("""
            INSERT INTO notifications(user_id,title,message,is_read)
            VALUES(%s,'Booking cancelled','Your booking has been cancelled and seats were released.',0)
        """, (current_user.id,))
        mysql.connection.commit()
        flash("Booking cancelled and seats released.", "success")
    except Exception as exc:
        mysql.connection.rollback()
        flash(str(exc), "danger")
    finally:
        cur.close()
    return redirect(url_for("customer.bookings"))

@customer_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    cur = mysql.connection.cursor()
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        if not full_name:
            flash("Full name is required.", "danger")
        else:
            cur.execute("UPDATE users SET full_name=%s,phone=%s WHERE user_id=%s",
                        (full_name, phone, current_user.id))
            mysql.connection.commit()
            current_user.full_name = full_name
            flash("Profile updated.", "success")
    cur.execute("SELECT full_name,email,phone,role FROM users WHERE user_id=%s", (current_user.id,))
    profile_row = cur.fetchone()
    cur.close()
    return render_template("profile.html", profile=profile_row)

@customer_bp.route("/support", methods=["GET", "POST"])
@login_required
def support():
    cur = mysql.connection.cursor()
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()
        if not subject or not message:
            flash("Subject and message are required.", "danger")
        else:
            cur.execute("""
                INSERT INTO support_tickets(user_id,subject,message,ticket_status)
                VALUES(%s,%s,%s,'open')
            """, (current_user.id, subject, message))
            mysql.connection.commit()
            flash("Support ticket submitted.", "success")
    cur.execute("""
        SELECT ticket_id,subject,message,ticket_status,created_at
        FROM support_tickets WHERE user_id=%s ORDER BY created_at DESC
    """, (current_user.id,))
    tickets = cur.fetchall()
    cur.close()
    return render_template("support.html", tickets=tickets)

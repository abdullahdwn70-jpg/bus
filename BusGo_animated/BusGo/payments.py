from flask import Blueprint, render_template, current_app, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import mysql
import requests
import hmac, hashlib

payments_bp = Blueprint("payments", __name__)

@payments_bp.route("/checkout/<int:booking_id>")
@login_required
def checkout(booking_id):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT b.*,p.payment_id,p.payment_status
        FROM bookings b JOIN payments p ON p.booking_id=b.booking_id
        WHERE b.booking_id=%s AND b.user_id=%s
    """, (booking_id, current_user.id))
    booking = cur.fetchone()
    cur.close()
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("customer.bookings"))
    if current_app.config["PAYMENT_MODE"] == "safepay":
        flash("Safepay checkout must be completed using your merchant account's enabled payment journey. See PAYMENT_SETUP.md before switching from demo mode.", "warning")
    return render_template("checkout.html", booking=booking)

@payments_bp.route("/demo-success/<int:booking_id>", methods=["POST"])
@login_required
def demo_success(booking_id):
    if current_app.config["PAYMENT_MODE"] != "demo":
        flash("Demo payments are disabled.", "danger")
        return redirect(url_for("customer.bookings"))
    cur = mysql.connection.cursor()
    try:
        mysql.connection.begin()
        cur.execute("SELECT booking_id FROM bookings WHERE booking_id=%s AND user_id=%s FOR UPDATE", (booking_id,current_user.id))
        booking = cur.fetchone()
        if not booking:
            raise ValueError("Booking not found.")
        cur.execute("UPDATE payments SET payment_status='paid' WHERE booking_id=%s AND payment_status='pending'", (booking_id,))
        cur.execute("UPDATE bookings SET booking_status='confirmed' WHERE booking_id=%s AND booking_status='pending'", (booking_id,))
        cur.execute("UPDATE trip_seats ts JOIN booking_seats bs ON bs.trip_seat_id=ts.trip_seat_id SET ts.seat_status='booked' WHERE bs.booking_id=%s AND ts.seat_status='held'", (booking_id,))
        mysql.connection.commit()
        flash("Demo payment accepted. This is not a real charge.", "success")
    except Exception as exc:
        mysql.connection.rollback()
        flash(str(exc), "danger")
    finally:
        cur.close()
    return redirect(url_for("customer.bookings"))

@payments_bp.route("/safepay/webhook", methods=["POST"])
def safepay_webhook():
    # Do not mark an order paid until the Safepay webhook signature and event
    # schema have been verified against the exact merchant configuration.
    secret = current_app.config.get("SAFEPAY_WEBHOOK_SECRET", "")
    signature = request.headers.get("X-SFPY-SIGNATURE", "")
    raw = request.get_data()
    if not secret or not signature:
        return {"error": "Webhook signature configuration missing"}, 400
    expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return {"error": "Invalid signature"}, 400
    # Event parsing and tracker-to-payment mapping must follow the enabled
    # Safepay product/webhook version configured for this merchant account.
    return {"received": True, "note": "Signature verified; event mapping not configured"}, 202

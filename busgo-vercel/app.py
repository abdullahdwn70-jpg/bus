from flask import Flask, render_template
from config import Config
from extensions import mysql, login_manager
from models import User
from auth import auth_bp
from customer import customer_bp
from admin import admin_bp
from payments import payments_bp

def create_app():
    app = Flask(__name__, static_folder="public/static", static_url_path="/static")
    app.config.from_object(Config)
    mysql.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.get(user_id)

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(payments_bp, url_prefix="/payments")

    @app.route("/")
    def home():
        cur = mysql.connection.cursor()
        cur.execute("SELECT city_id, city_name FROM cities ORDER BY city_name")
        cities = cur.fetchall()
        cur.execute("SELECT CURDATE() + INTERVAL 1 DAY AS next_date")
        next_date = cur.fetchone()["next_date"]
        cur.execute("SELECT COUNT(*) AS n FROM users WHERE role='customer'")
        customer_count = cur.fetchone()["n"]
        cur.execute("SELECT COUNT(*) AS n FROM trips WHERE status='scheduled' AND departure_time>=NOW()")
        future_trip_count = cur.fetchone()["n"]
        cur.execute("SELECT COUNT(*) AS n FROM buses WHERE status='active'")
        active_bus_count = cur.fetchone()["n"]
        cur.execute("SELECT COUNT(*) AS n FROM bookings")
        booking_count = cur.fetchone()["n"]
        cur.close()
        city_ids = {city["city_name"]: city["city_id"] for city in cities}
        return render_template("index.html", cities=cities, city_ids=city_ids, next_travel_date=next_date,
                               customer_count=customer_count, future_trip_count=future_trip_count,
                               active_bus_count=active_bus_count, booking_count=booking_count)

    @app.errorhandler(404)
    def not_found(error):
        return render_template("404.html"), 404

    @app.route("/privacy")
    def privacy():
        return render_template("privacy.html")

    @app.route("/terms")
    def terms():
        return render_template("terms.html")

    @app.route("/newsletter", methods=["POST"])
    def newsletter():
        from flask import flash, redirect, request, url_for
        email = request.form.get("email", "").strip().lower()
        if "@" not in email or "." not in email:
            flash("Enter a valid email address.", "danger")
        else:
            flash("You’re subscribed to BusGo travel updates.", "success")
        return redirect(request.referrer or url_for("home"))

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)

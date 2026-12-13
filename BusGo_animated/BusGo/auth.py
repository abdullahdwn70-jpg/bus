from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import mysql
from models import User

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "danger")
            return redirect(url_for("auth.register"))
        cur = mysql.connection.cursor()
        try:
            cur.execute(
                "INSERT INTO users(full_name,email,phone,password_hash,role) VALUES(%s,%s,%s,%s,'customer')",
                (name, email, phone, generate_password_hash(password))
            )
            mysql.connection.commit()
            uid = cur.lastrowid
            cur.execute("SELECT user_id,full_name,email,role FROM users WHERE user_id=%s", (uid,))
            row = cur.fetchone()
            login_user(User(row))
            flash("Your BusGo account is ready.", "success")
            return redirect(url_for("customer.dashboard"))
        except Exception:
            mysql.connection.rollback()
            flash("That email may already be registered. Please try another.", "warning")
        finally:
            cur.close()
    return render_template("register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        row = cur.fetchone()
        cur.close()
        if row and check_password_hash(row["password_hash"], password):
            login_user(User(row))
            return redirect(url_for("admin.dashboard") if row["role"] == "admin" else url_for("customer.dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@auth_bp.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("home"))

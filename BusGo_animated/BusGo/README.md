# BusGo — Bus Ticket Reservation System

University DBMS project using Python Flask, MySQL, Bootstrap, HTML, CSS and JavaScript.

## Features in this starter
- Customer registration/login with password hashing
- Customer dashboard and booking history
- Bus search by route and date
- Seat selection
- Transactional seat hold to reduce double-booking races
- Booking and payment records
- Admin dashboard and bus creation
- Premium blue/white responsive interface
- Realistic Pakistan city, bus and route sample data
- Demo payment mode, safely separated from real payments

## Requirements
- Python 3.10+
- MySQL 8.0+
- VS Code (recommended)

## Installation
1. Create a MySQL database by running `database/schema.sql` in MySQL Workbench.
2. Run `database/sample_data.sql` to insert sample cities, buses, routes, trips and seats.
3. Create a virtual environment:
   - Windows: `py -m venv .venv`
   - Activate: `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Copy `.env.example` to `.env`, then set your MySQL password and a strong Flask secret.
6. Run: `python app.py`
7. Open `http://127.0.0.1:5000`.

## Create an admin
Register a normal account first, then run this SQL in MySQL Workbench:
`UPDATE users SET role='admin' WHERE email='your-email@example.com';`
Sign out and sign in again.

## Sample search
The sample data creates trips for tomorrow (database server date) on:
- Lahore → Islamabad
- Lahore → Multan

Use the date shown by MySQL's `CURDATE()` when searching.

## Known next implementation tasks
This is the first runnable project milestone, not a production deployment:
- Complete Safepay's merchant-specific hosted/client payment and 3DS flow.
- Verify webhook event structure/signature exactly against the configured Safepay product.
- Add booking expiry and release held seats if checkout is abandoned.
- Add cancellation/refund workflow, trip CRUD, route CRUD and reports.
- Add CSRF protection, rate limiting, email verification and production deployment configuration.
- Add tests and migrations.

Never use demo payment mode to accept actual customer funds.

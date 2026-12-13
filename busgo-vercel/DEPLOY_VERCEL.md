# Deploy BusGo (full app) on Vercel

Vercel runs the Flask app as a serverless function, but it has no database, so you need a **hosted MySQL**.
Any MySQL 8 provider works (Aiven, Railway, TiDB Cloud, Clever Cloud, etc.).

## 1. Create the database
1. Create a hosted MySQL database named `busgo` and note host, port, user and password.
2. Locally: `pip install -r requirements.txt`, copy `.env.example` to `.env` and fill in the `MYSQL_*` values.
3. Create tables and sample data: `python database/setup_db.py` (use `--no-sample` for tables only).

## 2. Deploy
1. Push this folder to GitHub, then import it in Vercel (Framework Preset: **Other**), or run `vercel` in this folder.
2. In Project Settings > Environment Variables add: `FLASK_SECRET_KEY`, `MYSQL_HOST`, `MYSQL_PORT`,
   `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`, `MYSQL_SSL=true`, `PAYMENT_MODE=demo`, `BASE_URL=https://<your-app>.vercel.app`.
3. Redeploy.

## 3. Make an admin
Register on the site, then run locally: `python database/setup_db.py --admin you@example.com`, and sign in again.

## Notes
- Static files live in `public/static` (served by Vercel's CDN). All other routes go to `api/index.py`.
- Demo payment mode is for testing only. Never use it to take real money.
- Sample trips are created for the day after you run setup; re-run `python database/setup_db.py` or add trips in the admin panel later.

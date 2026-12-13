from flask_login import UserMixin
from extensions import mysql

class User(UserMixin):
    def __init__(self, row):
        self.id = str(row["user_id"])
        self.full_name = row["full_name"]
        self.email = row["email"]
        self.role = row["role"]

    @staticmethod
    def get(user_id):
        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT user_id, full_name, email, role FROM users WHERE user_id=%s",
            (user_id,)
        )
        row = cur.fetchone()
        cur.close()
        return User(row) if row else None

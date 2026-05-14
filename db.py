import pymysql
import pymysql.cursors
from config import Config


class Database:
    def _conn(self):
        return pymysql.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            port=Config.DB_PORT,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True
        )

    def init_db(self):
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id BIGINT PRIMARY KEY,
                        name VARCHAR(100) NOT NULL,
                        email VARCHAR(255) NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS events (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        event_name VARCHAR(100) NOT NULL,
                        person_name VARCHAR(100) NOT NULL,
                        day TINYINT NOT NULL,
                        month TINYINT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )
                """)

    def get_user(self, user_id):
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                return cur.fetchone()

    def create_user(self, user_id, name, email):
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (id, name, email) VALUES (%s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE name=%s, email=%s",
                    (user_id, name, email, name, email)
                )

    def add_event(self, user_id, event_name, person_name, day, month):
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO events (user_id, event_name, person_name, day, month) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (user_id, event_name, person_name, day, month)
                )

    def get_events(self, user_id):
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM events WHERE user_id = %s ORDER BY month, day",
                    (user_id,)
                )
                return cur.fetchall()

    def delete_event(self, event_id):
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM events WHERE id = %s", (event_id,))

    def update_event(self, event_id, **kwargs):
        allowed = {"event_name", "person_name", "day", "month"}
        fields = {k: v for k, v in kwargs.items() if k in allowed}
        if not fields:
            return
        set_clause = ", ".join(f"{k} = %s" for k in fields)
        values = list(fields.values()) + [event_id]
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute(f"UPDATE events SET {set_clause} WHERE id = %s", values)

    def get_tomorrow_events(self, day, month):
        """Returns all events for a given day-month with user info."""
        with self._conn() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT e.*, u.email, u.name AS user_name
                    FROM events e
                    JOIN users u ON e.user_id = u.id
                    WHERE e.day = %s AND e.month = %s
                """, (day, month))
                return cur.fetchall()

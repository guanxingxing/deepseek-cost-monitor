import sqlite3
import os
from datetime import datetime, date


class Storage:
    def __init__(self, db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS balance_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                balance REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT 'CNY'
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )""")

    def save_snapshot(self, balance, currency="CNY"):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO balance_snapshots (timestamp, balance, currency) VALUES (?, ?, ?)",
                (datetime.now().isoformat(), balance, currency),
            )

    def get_latest_snapshot(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT timestamp, balance, currency FROM balance_snapshots ORDER BY id DESC LIMIT 1"
            )
            return cursor.fetchone()

    def get_snapshots_for_date(self, date_obj):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT timestamp, balance FROM balance_snapshots WHERE date(timestamp) = ? ORDER BY timestamp",
                (date_obj.isoformat(),),
            )
            return cursor.fetchall()

    def get_all_dates(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT DISTINCT date(timestamp) FROM balance_snapshots ORDER BY date(timestamp)"
            )
            return [row[0] for row in cursor.fetchall()]

    def get_setting(self, key, default=None):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT value FROM settings WHERE key = ?", (key,)
            )
            row = cursor.fetchone()
            return row[0] if row else default

    def set_setting(self, key, value):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )

    def snapshot_count(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM balance_snapshots")
            return cursor.fetchone()[0]

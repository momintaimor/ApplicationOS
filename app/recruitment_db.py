import sqlite3
from pathlib import Path
DB_PATH = Path(__file__).resolve().parent.parent / "applications.db"
def initialize():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recruitment_emails (
                gmail_id TEXT PRIMARY KEY,
                sender TEXT,
                subject TEXT,
                category TEXT,
                received_at TEXT,
                snippet TEXT,
                deadline TEXT,
                reviewed INTEGER DEFAULT 0,
                imported_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
def save_email(gmail_id, sender, subject, category,
               received_at, snippet, deadline=None):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO recruitment_emails
            (gmail_id, sender, subject, category,
             received_at, snippet, deadline)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            gmail_id, sender, subject, category,
            received_at, snippet, deadline
        ))
        return cursor.rowcount > 0
def summary():
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute("""
            SELECT category, COUNT(*)
            FROM recruitment_emails
            GROUP BY category
        """).fetchall()
if __name__ == "__main__":
    initialize()
    print("Recruitment database initialized successfully.")
    print("Database:", DB_PATH)
    print("Stored categories:", summary())

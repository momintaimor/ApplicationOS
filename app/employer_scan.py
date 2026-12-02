import sqlite3
from recruitment_db import DB_PATH, initialize
from employer_match import identify_employer
initialize()
with sqlite3.connect(DB_PATH) as conn:
    rows = conn.execute("""
        SELECT sender, subject, category
        FROM recruitment_emails
    """).fetchall()
print("EMPLOYER IDENTIFICATION REPORT")
print("=" * 60)
for sender, subject, category in rows:
    company, confidence = identify_employer(sender, subject)
    print(f"{company} | {category} | {confidence}")

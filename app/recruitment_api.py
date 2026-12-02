import sqlite3
from fastapi import APIRouter, HTTPException
from app.recruitment_db import DB_PATH, initialize
router = APIRouter(prefix="/api/recruitment")
@router.get("/emails")
def get_emails():
    initialize()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT *
            FROM recruitment_emails
            ORDER BY imported_at DESC
        """).fetchall()
    return [dict(row) for row in rows]
@router.get("/summary")
def get_summary():
    initialize()
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("""
            SELECT category, COUNT(*)
            FROM recruitment_emails
            GROUP BY category
        """).fetchall()
    return dict(rows)
@router.get("/deadlines")
def get_deadlines():
    initialize()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT *
            FROM recruitment_emails
            WHERE deadline IS NOT NULL
            AND reviewed = 0
        """).fetchall()
    return [dict(row) for row in rows]
@router.post("/review/{gmail_id}")
def mark_reviewed(gmail_id: str):
    initialize()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            UPDATE recruitment_emails
            SET reviewed = 1
            WHERE gmail_id = ?
        """, (gmail_id,))
        if cursor.rowcount == 0:
            raise HTTPException(404, "Email not found")
    return {"success": True}
from app.intelligence_api import synchronize
@router.post("/sync")
def synchronize_gmail():
    return synchronize()

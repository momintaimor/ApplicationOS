import sqlite3
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from app.intelligence import employer
from app.recruitment_db import initialize, DB_PATH
router=APIRouter()
@router.get('/intelligence')
def page(): return FileResponse(Path(__file__).with_name('intelligence.html'))
@router.get('/api/intelligence/emails')
def emails():
    initialize()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory=sqlite3.Row
        rows=[dict(r) for r in conn.execute('SELECT * FROM recruitment_emails ORDER BY imported_at DESC')]
    return [{**r,'company':employer(r['sender'],r['subject'])} for r in rows]
@router.post('/api/intelligence/sync')
def synchronize():
    raise HTTPException(410, 'This legacy sync is retired. Open /mail-review to import a selected label.')

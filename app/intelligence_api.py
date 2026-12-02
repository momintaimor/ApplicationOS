import sqlite3, threading
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from app.intelligence import sync, employer
from app.recruitment_db import initialize, DB_PATH
router=APIRouter()
lock=threading.Lock()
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
    if not lock.acquire(False): raise HTTPException(409,'Sync already running')
    try: return sync()
    except Exception: raise HTTPException(500,'Sync failed. Check Gmail authorization and local configuration.')
    finally: lock.release()

import os
from datetime import date
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import create_engine, String, Date, Text, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

Status = Literal['Saved','Applied','Assessment','Interview','Offer','Rejected','Withdrawn']
class Application(BaseModel):
    company: str = Field(min_length=1,max_length=150)
    role: str = Field(min_length=1,max_length=150)
    status: Status = 'Saved'
    url: HttpUrl | None = None
    applied: date | None = None
    deadline: date | None = None
    next_action: str = Field(default='',max_length=500)
    notes: str = Field(default='',max_length=5000)
class Base(DeclarativeBase): pass
class Record(Base):
    __tablename__='applications'
    id: Mapped[int] = mapped_column(primary_key=True)
    company: Mapped[str] = mapped_column(String(150))
    role: Mapped[str] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(30))
    url: Mapped[str|None] = mapped_column(Text)
    applied: Mapped[date|None] = mapped_column(Date)
    deadline: Mapped[date|None] = mapped_column(Date)
    next_action: Mapped[str] = mapped_column(Text)
    notes: Mapped[str] = mapped_column(Text)

def create_app(database_url=None):
    engine=create_engine(database_url or os.getenv('DATABASE_URL','sqlite:///applications.db'))
    Base.metadata.create_all(engine)
    api=FastAPI(title='ApplicationOS',version='0.1.0')
    def serialize(r): return {'id':r.id, **{k:getattr(r,k) for k in Application.model_fields}}
    @api.get('/')
    def home(): return FileResponse(Path(__file__).with_name('index.html'))
    @api.get('/api/applications')
    def listing():
        with Session(engine) as s: return [serialize(r) for r in s.scalars(select(Record).order_by(Record.id.desc()))]
    @api.post('/api/applications',status_code=201)
    def create(a:Application):
        with Session(engine) as s:
            r=Record(**a.model_dump(mode='python',exclude={'url'}),url=str(a.url) if a.url else None);s.add(r);s.commit();s.refresh(r);return serialize(r)
    @api.put('/api/applications/{id}')
    def update(id:int,a:Application):
        with Session(engine) as s:
            r=s.get(Record,id)
            if not r: raise HTTPException(404,'Application not found')
            for k,v in a.model_dump().items(): setattr(r,k,str(v) if k=='url' and v else v)
            s.commit();s.refresh(r);return serialize(r)
    @api.delete('/api/applications/{id}',status_code=204)
    def delete(id:int):
        with Session(engine) as s:
            r=s.get(Record,id)
            if not r: raise HTTPException(404,'Application not found')
            s.delete(r);s.commit()
    return api
app=create_app()

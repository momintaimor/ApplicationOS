import os
import csv
import io
from datetime import date
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator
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
    @field_validator('company', 'role')
    @classmethod
    def nonblank(cls, v):
        v = v.strip()
        if not v: raise ValueError('Must not be blank')
        return v
class CsvImport(BaseModel):
    csv: str = Field(max_length=2_000_000)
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

from app.mail_review import queue_model
from app.mail_review_api import build_router
MailReview = queue_model(Base)

def create_app(database_url=None):
    engine=create_engine(database_url or os.getenv('DATABASE_URL','sqlite:///applications.db'))
    Base.metadata.create_all(engine)
    api=FastAPI(title='ApplicationOS',version='0.3.0')
    def serialize(r): return {'id':r.id, **{k:getattr(r,k) for k in Application.model_fields}}
    def key(company, role):
        return (' '.join(company.split()).casefold(), ' '.join(role.split()).casefold())
    def duplicate(s, a, exclude=None):
        return any(r.id != exclude and key(r.company,r.role)==key(a.company,a.role)
                   for r in s.scalars(select(Record)))
    @api.post('/api/import')
    def import_csv(payload: CsvImport):
        try:
            reader = csv.DictReader(io.StringIO(payload.csv.lstrip('\ufeff')), strict=True)
            if not reader.fieldnames or not {'company','role'}.issubset(reader.fieldnames):
                raise HTTPException(422,'CSV requires company and role columns')
            rows = list(reader)
        except csv.Error as e: raise HTTPException(422,str(e))
        if len(rows)>5000: raise HTTPException(422,'Limit: 5000 rows')
        imported=0; skipped=0; errors=[]
        with Session(engine) as s:
            seen={key(r.company,r.role) for r in s.scalars(select(Record))}
            for i,row in enumerate(rows,2):
                try:
                    if None in row: raise ValueError('Extra columns')
                    data={k:v for k,v in row.items() if k in Application.model_fields and v not in ('',None)}
                    a=Application(**data)
                except (ValidationError,ValueError) as e:
                    errors.append({'row':i,'message':str(e)[:300]});continue
                k=key(a.company,a.role)
                if k in seen: skipped+=1;continue
                s.add(Record(**a.model_dump(exclude={'url'}),url=str(a.url) if a.url else None))
                seen.add(k);imported+=1
            s.commit()
        return {'imported':imported,'duplicates':skipped,'errors':errors}
    @api.get('/')
    def home(): return FileResponse(Path(__file__).with_name('index.html'))
    @api.get('/api/applications')
    def listing():
        with Session(engine) as s: return [serialize(r) for r in s.scalars(select(Record).order_by(Record.id.desc()))]
    @api.post('/api/applications',status_code=201)
    def create(a:Application):
        with Session(engine) as s:
            if duplicate(s,a): raise HTTPException(409,'Company and role already exist')
            r=Record(**a.model_dump(mode='python',exclude={'url'}),url=str(a.url) if a.url else None);s.add(r);s.commit();s.refresh(r);return serialize(r)
    @api.put('/api/applications/{id}')
    def update(id:int,a:Application):
        with Session(engine) as s:
            r=s.get(Record,id)
            if not r: raise HTTPException(404,'Application not found')
            if duplicate(s,a,id): raise HTTPException(409,'Company and role already exist')
            for k,v in a.model_dump().items(): setattr(r,k,str(v) if k=='url' and v else v)
            s.commit();s.refresh(r);return serialize(r)
    @api.delete('/api/applications/{id}',status_code=204)
    def delete(id:int):
        with Session(engine) as s:
            r=s.get(Record,id)
            if not r: raise HTTPException(404,'Application not found')
            s.delete(r);s.commit()
    api.include_router(build_router(engine, MailReview, Record, Application, duplicate))
    return api
app=create_app()
from app.recruitment_api import router as recruitment_router
app.include_router(recruitment_router)
from pathlib import Path
from fastapi.responses import FileResponse
@app.get("/recruitment")
def recruitment_dashboard():
    return FileResponse(
        Path(__file__).resolve().parent / "recruitment.html"
    )

from app.intelligence_api import router as intelligence_router
app.include_router(intelligence_router)


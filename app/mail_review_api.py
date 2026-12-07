"""Loopback-only UI and API for the labeled, metadata-only Gmail queue."""

from pathlib import Path
from threading import Lock
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.mail_review import examples, is_regression, suggestions


STATES = Literal['Saved','Applied','Assessment','Interview','Offer','Rejected','Withdrawn']
FOLDER = Path(__file__).resolve().parent
LOCAL = {'localhost','127.0.0.1','::1'}
HEADERS = {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
           'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"}


def local_only(request: Request):
    if request.url.hostname not in LOCAL or request.headers.get('sec-fetch-site') == 'cross-site':
        raise HTTPException(403,'Use the local loopback address for Mail review.')
    if request.method not in ('GET','HEAD'):
        origin=request.headers.get('origin')
        if request.headers.get('x-applicationos-local')!='1' or (origin and origin!=f'{request.url.scheme}://{request.url.netloc}'):
            raise HTTPException(403,'Send changes only from the local ApplicationOS page.')


class ImportRequest(BaseModel):
    label: str=Field(min_length=1,max_length=225)
    days: int=Field(ge=1,le=30,default=14)
    limit: int=Field(ge=1,le=50,default=20)


class Review(BaseModel):
    target: Literal["existing","new","dismiss"]
    application_id: int | None = Field(default=None,ge=1)
    expected_status: STATES | None = None
    status: STATES | None = None
    company: str = Field(default="",max_length=150)
    role: str = Field(default="",max_length=150)


def build_router(engine, table, application, application_schema, duplicate):
    router=APIRouter(dependencies=[Depends(local_only)])
    lock=Lock()

    def saved(candidates,skipped=0):
        added=existing=0
        with Session(engine) as s:
            for data in candidates:
                try:
                    with s.begin_nested():
                        s.add(table(**data))
                        s.flush()
                    added+=1
                except IntegrityError:
                    existing+=1
            s.commit()
        return {"added":added,"existing":existing,"skipped":skipped}

    @router.get('/mail-review')
    def page():
        return FileResponse(FOLDER/'mail_review.html',headers=HEADERS)

    @router.get('/mail-review.js')
    def script():
        return FileResponse(FOLDER/'mail_review.js',headers=HEADERS,media_type='text/javascript')

    @router.get('/api/mail-review/items')
    def listing():
        from fastapi.responses import JSONResponse
        with Session(engine) as s:
            rows=s.scalars(select(table).where(table.state=='pending').order_by(table.received,table.id))
            data=[{"id":r.id,"source":r.source,"company":r.suggested_company,"role":r.suggested_role,
                   "status":r.suggested_status,"received":r.received.date().isoformat()} for r in rows]
        return JSONResponse(data,headers=HEADERS)

    @router.post('/api/mail-review/samples')
    def sample():
        return saved(examples())

    @router.post('/api/mail-review/gmail')
    def gmail(payload: ImportRequest):
        from app.gmail_sync import get_service
        if not lock.acquire(blocking=False):
            raise HTTPException(409,'A labeled Gmail import is already running.')
        try:
            name=payload.label.strip()
            if not name:
                raise HTTPException(422,'Enter your exact custom Gmail label.')
            try:
                client=get_service()
            except FileNotFoundError:
                raise HTTPException(409,'Gmail is not configured locally. You can still try sample mail.') from None
            except Exception:
                raise HTTPException(409,'Gmail authorization is not valid. Check the local setup instructions.') from None
            try:
                candidates,skipped=suggestions(client,name,payload.days,payload.limit)
            except ValueError as exc:
                raise HTTPException(422,str(exc)) from None
            except Exception:
                # Provider errors can contain URLs or private mailbox details; do not echo them.
                raise HTTPException(502,'Gmail import did not complete. Check the label and authorization, then try again.') from None
            return saved(candidates,skipped)
        finally:
            lock.release()

    @router.post('/api/mail-review/{item_id}/review')
    def review(item_id: str, payload: Review):
        if len(item_id)!=64 or any(c not in '0123456789abcdef' for c in item_id):
            raise HTTPException(404,'Mail item not found.')
        with Session(engine) as s:
            item=s.get(table,item_id)
            if item is None:
                raise HTTPException(404,'Mail item not found.')
            state='dismissed' if payload.target=='dismiss' else 'approved'
            claimed=s.execute(update(table).where(table.id==item_id,table.state=='pending').values(state=state)).rowcount
            if claimed!=1:
                raise HTTPException(409,'This suggestion was already reviewed.')
            linked=None
            if payload.target=='existing':
                linked=s.get(application,payload.application_id) if payload.application_id else None
                if linked is None or not payload.expected_status:
                    raise HTTPException(422,'Choose an existing application, then review its current status.')
                if linked.status!=payload.expected_status:
                    raise HTTPException(409,'That application changed. Refresh the queue before reviewing it again.')
                if payload.status and is_regression(linked.status,payload.status):
                    raise HTTPException(409,'This would replace a later or closed status. Choose “Keep current status” or dismiss.')
                if payload.status:
                    changed=s.execute(update(application).where(application.id==linked.id,
                        application.status==payload.expected_status).values(status=payload.status)).rowcount
                    if changed!=1:
                        raise HTTPException(409,'That application changed. Refresh the queue.')
            elif payload.target=='new':
                try:
                    checked=application_schema(company=payload.company,role=payload.role,status=payload.status or 'Saved')
                except ValueError:
                    raise HTTPException(422,'Enter a company and role to create a new application.') from None
                if duplicate(s,checked):
                    raise HTTPException(409,'That company and role already exist. Choose the existing application.')
                linked=application(company=checked.company,role=checked.role,status=checked.status,
                                   applied=item.received.date() if checked.status=='Applied' else None,
                                   url=None,deadline=None,next_action='',notes='')
                s.add(linked)
                s.flush()
            item.linked_id=linked.id if linked is not None else None
            s.commit()
            return {"state":state,"application_id":item.linked_id}
    return router

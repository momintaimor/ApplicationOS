from datetime import UTC, datetime, timedelta
import sqlite3

from fastapi.testclient import TestClient
from app.main import create_app
from app.mail_review import suggestions


LOCAL = {'X-ApplicationOS-Local':'1','Origin':'http://127.0.0.1:8000'}
NOW = datetime(2027,1,20,tzinfo=UTC)

def local(tmp_path):
    return TestClient(create_app('sqlite:///'+str(tmp_path/'local.db')),base_url='http://127.0.0.1:8000')

def get_queue(c):
    return c.get('/api/mail-review/items').json()

def post(c, endpoint, body=None):
    return c.post('/api/mail-review/'+endpoint,headers=LOCAL,json=body or {})

def review(c,item,data):
    return post(c,item['id']+'/review',data)

def test_local_root_and_sample_review_flow(tmp_path,monkeypatch):
    def must_not_contact_gmail():
        raise AssertionError("Demo must never contact Gmail.")
    monkeypatch.setattr('app.gmail_sync.get_service',must_not_contact_gmail)
    c=local(tmp_path)
    assert 'href="/mail-review"' in c.get('/').text
    screen=c.get('/mail-review')
    assert screen.status_code==200
    assert 'Load fictional sample mail' in screen.text
    assert screen.headers['cache-control']=='no-store'
    assert 'fetch(' in c.get('/mail-review.js').text
    assert post(c,'samples').json()=={'added':3,'existing':0,'skipped':0}
    assert post(c,'samples').json()['existing']==3
    assert c.get('/api/applications').json()==[]
    applied,assessment,interview=get_queue(c)
    create=review(c,applied,{'target':'new','company':applied['company'],'role':applied['role'],'status':'Applied'})
    assert create.status_code==200,create.text
    r=c.get('/api/applications').json()[0]
    c.put(f'/api/applications/{r["id"]}',json={**r,'notes':'Private notes','url':'https://example.com/posting','deadline':'2027-03-01'})
    for item,before,after in ((assessment,'Applied','Assessment'),(interview,'Assessment','Interview')):
        response=review(c,item,{'target':'existing','application_id':r['id'],'status':after,'expected_status':before})
        assert response.status_code==200,response.text
    results=c.get('/api/applications').json()
    assert len(results)==1 and results[0]['status']=='Interview'
    assert results[0]['notes']=='Private notes' and results[0]['url']=='https://example.com/posting'
    assert results[0]['deadline']=='2027-03-01'
    assert get_queue(c)==[]
    assert post(c,'samples').json()['existing']==3
    assert get_queue(c)==[]

def test_stale_regressive_duplicate_and_dismissal(tmp_path):
    c=local(tmp_path)
    post(c,'samples')
    applied,assessment,interview=get_queue(c)
    data={'company':applied['company'],'role':applied['role'],'status':'Interview'}
    app=c.post('/api/applications',json=data).json()
    change={'target':'existing','application_id':app['id'],'status':'Applied'}
    assert review(c,applied,change|{'expected_status':'Saved'}).status_code==409
    assert review(c,applied,change|{'expected_status':'Interview'}).status_code==409
    assert review(c,assessment,{'target':'new',**data}).status_code==409
    assert len(get_queue(c))==3
    assert review(c,applied,{'target':'dismiss'}).status_code==200
    assert review(c,applied,{'target':'dismiss'}).status_code==409
    assert len(c.get('/api/applications').json())==1
    assert c.get('/api/applications').json()[0]['status']=='Interview'


def test_legacy_sync_is_retired_on_real_entrypoint():
    from app.main import app
    c=TestClient(app,base_url='http://127.0.0.1:8000')
    assert c.post('/api/intelligence/sync').status_code==410
    assert c.post('/api/recruitment/sync').status_code==410

class Fake:
    def __init__(self, messages, label_id='Label_42'):
        self.calls=[]
        self.messages_data=messages
        self.label_id=label_id
    def users(self): return self
    def labels(self):
        return ListEndpoint(self,True)
    def messages(self):
        return ListEndpoint(self,False)

class RequestResult:
    def __init__(self,payload): self.payload=payload
    def execute(self): return self.payload

class ListEndpoint:
    def __init__(self,owner,labels):
        self.owner=owner
        self.labels=labels
    def list(self,**kwargs):
        calls=self.owner.calls; calls.append(('labels' if self.labels else 'list',kwargs))
        if self.labels: return RequestResult({'labels':[{'name':'Recruiting','id':self.owner.label_id,'type':'user'},
                                                       {'name':'INBOX','id':'INBOX','type':'system'}]})
        return RequestResult({'messages':[{'id':i} for i in self.owner.messages_data], 'nextPageToken':'do-not-fetch'})
    def get(self,**kwargs):
        self.owner.calls.append(('metadata',kwargs))
        return RequestResult(self.owner.messages_data[kwargs['id']])

def message(subject, *, stamp=NOW, labels=('Label_42',)):
    return {'internalDate':str(int(stamp.timestamp()*1000)), 'labelIds':list(labels),
            'payload':{'headers':[{'name':'Subject','value':subject},{'name':'From','value':'Private Name <private@example.org>'}],
                       'body':{'data':'Raw message should never be read or stored'}},
            'snippet':'Private snippet should never be stored'}

def test_metadata_only_and_bounded_label(tmp_path,monkeypatch):
    recent=datetime.now(UTC)-timedelta(hours=2)
    fake=Fake({'good':message('Assessment invitation: Software Intern at Example Lab',stamp=recent),
               'promo':message('Job alert: Featured internships',stamp=recent),
               'old':message('Assessment invitation: Intern at Old Lab',stamp=recent-timedelta(days=60)),
               'moved':message('Interview invitation: Intern at Wrong Lab',stamp=recent,labels=('Label_10',)),
               'sent':message('Interview invitation: Intern at Sent Lab',stamp=recent,labels=('Label_42','SENT')),
               'unrelated':message('Coffee break',stamp=recent)})
    monkeypatch.setattr('app.gmail_sync.get_service',lambda:fake)
    c=local(tmp_path)
    response=post(c,'gmail',{'label':'Recruiting','days':5,'limit':6})
    assert response.json()=={'added':1,'existing':0,'skipped':5},response.text
    assert fake.calls[1][1]['labelIds']==['Label_42']
    assert fake.calls[1][1]['maxResults']==6 and 'after:' in fake.calls[1][1]['q']
    for kind,args in fake.calls[2:]:
        assert kind=='metadata'
        assert args['format']=='metadata' and args['metadataHeaders']==['From','Subject']
        assert 'body' not in args['fields'] and 'snippet' not in args['fields']
    assert post(c,'gmail',{'label':'Recruiting','days':5,'limit':6}).json()['existing']==1
    listing=get_queue(c)
    assert listing[0]['company']=='Example Lab' and listing[0]['role']=='Software Intern'
    assert listing[0]['status']=='Assessment' and len(listing[0]['id'])==64
    with sqlite3.connect(tmp_path/'local.db') as s:
        saved=repr(s.execute('select * from mail_review_queue').fetchall())
        for private in ('Raw message','Private Name','private@example.org','Private snippet','Assessment invitation'):
            assert private not in saved

def test_exact_custom_label_validation_and_loopback(tmp_path):
    fake=Fake({})
    for bad in ('INBOX','nonexistent'):
        try:
            suggestions(fake,bad,5,6,NOW)
            assert False
        except ValueError as e:
            assert 'exact name' in str(e)
    assert [kind for kind,_ in fake.calls]==['labels','labels']
    c=local(tmp_path)
    assert c.post('/api/mail-review/samples',json={}).status_code==403
    assert c.post('/api/mail-review/samples',headers={'X-ApplicationOS-Local':'1','Origin':'https://bad.example'},json={}).status_code==403
    assert c.get('/api/mail-review/items',headers={'Host':'bad.example'}).status_code==403

from fastapi.testclient import TestClient
from app.main import create_app

def test_lifecycle(tmp_path):
    c=TestClient(create_app('sqlite:///'+str(tmp_path/'test.db')))
    assert c.get('/').status_code==200
    a={'company':'Example','role':'Software Intern','deadline':'2027-01-01'}
    r=c.post('/api/applications',json=a);assert r.status_code==201
    i=r.json()['id'];assert len(c.get('/api/applications').json())==1
    assert c.put(f'/api/applications/{i}',json={**a,'status':'Assessment'}).json()['status']=='Assessment'
    assert c.delete(f'/api/applications/{i}').status_code==204
    assert c.get('/api/applications').json()==[]
    assert c.delete(f'/api/applications/{i}').status_code==404

def test_validation(tmp_path):
    c=TestClient(create_app('sqlite:///'+str(tmp_path/'test.db')))
    for a in [{'company':'','role':'Intern'},{'company':'X','role':'Intern','status':'Bad'},{'company':'X','role':'Intern','url':'javascript:alert(1)'}]:
        assert c.post('/api/applications',json=a).status_code==422

def test_persistence(tmp_path):
    url='sqlite:///'+str(tmp_path/'test.db')
    c=TestClient(create_app(url));c.post('/api/applications',json={'company':'X','role':'Intern'})
    assert TestClient(create_app(url)).get('/api/applications').json()[0]['company']=='X'

def test_duplicates(tmp_path):
    c=TestClient(create_app('sqlite:///'+str(tmp_path/'test.db')))
    assert c.post('/api/applications',json={'company':'Acme','role':'Intern'}).status_code==201
    assert c.post('/api/applications',json={'company':' acme ','role':'INTERN'}).status_code==409
    assert c.post('/api/applications',json={'company':'Acme','role':'Other'}).status_code==201
    assert c.put('/api/applications/2',json={'company':'Acme','role':'Intern'}).status_code==409

def test_import(tmp_path):
    c=TestClient(create_app('sqlite:///'+str(tmp_path/'test.db')))
    r=c.post('/api/import',json={'csv':'company,role,status,deadline\nAcme,Intern,Applied,2027-01-01\nACME,intern,Saved,\nBeta,Intern,Bad,\nGamma,Engineer,Saved,\n'})
    assert r.status_code==200
    assert r.json()['imported']==2 and r.json()['duplicates']==1 and len(r.json()['errors'])==1
    assert len(c.get('/api/applications').json())==2
    assert c.post('/api/import',json={'csv':'wrong,header\na,b'}).status_code==422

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

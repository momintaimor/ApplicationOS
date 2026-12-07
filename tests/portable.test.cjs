const test = require('node:test');
const assert = require('node:assert/strict');
const t = require('../docs/tracker.js');

test('same company and role can have different requisitions',()=>{
  const base={company:'Example Studio',role:'Software Intern'};
  const existing={...t.normalize({...base,url:'https://job-boards.greenhouse.io/example/jobs/123?gh_src=feed'}),id:'1'};
  assert(t.duplicate([existing],t.normalize({...base,url:'https://boards.greenhouse.io/example/jobs/123'})));
  assert.equal(t.duplicate([existing],t.normalize({...base,url:'https://job-boards.greenhouse.io/example/jobs/124'})),undefined);
  assert.equal(t.duplicate([existing],existing,'1'),undefined);
  assert.equal(t.duplicate([existing],t.normalize({...base,url:'https://job-boards.greenhouse.io/different/jobs/123'})),undefined);
});

test('imports legacy CSV, skips repeated rows and reports errors',()=>{
  const data='\uFEFFcompany,role,status,deadline,notes\r\n"Example, Inc.","Engineer","Interview",2027-02-10,"line 1\nsaid ""hi"""\r\n"example, inc.",Engineer,Applied,2027-03-01,repeat\r\nBeta,Engineer,Applied,2027-02-30,invalid date';
  const {added,duplicates,errors}=t.prepareImport(data,[]);
  assert.equal(added.length,1);
  assert.equal(added[0].notes,'line 1\nsaid "hi"');
  assert.equal(duplicates,1);
  assert.match(errors[0],/valid YYYY-MM-DD/);
  assert.throws(()=>t.prepareImport('a,b\n1,2',[]),/requires company and role/);
  assert.throws(()=>t.prepareImport('company,role\n"bad,good',[]),/not closed/);
});

test('end-to-end record model: create, revise to interview, export and reimport',()=>{
  const saved=t.normalize({company:'Sample',role:'Engineer',status:'Saved',url:'https://example.com/jobs/42',deadline:'2027-04-10'});
  assert.equal(t.due(saved,'2027-04-10'),true);
  assert.equal(t.due(saved,'2027-04-09'),false);
  const booked=t.normalize({...saved,status:'Interview',next_action:'Confirm the time',notes:'They wrote "Tuesday", see calendar.'});
  const exported=t.csv([booked]);
  assert.deepEqual(t.prepareImport(exported,[]).added,[booked]);
  assert.equal(t.prepareImport(exported,[booked]).duplicates,1);
  assert.equal(t.due({...booked,status:'Rejected'},'2027-04-11'),false);
});

test('spreadsheet exports neutralize formulas and reject executable links',()=>{
  assert.throws(()=>t.normalize({company:'Sample',role:'Intern',url:'javascript:alert(1)'}),/HTTP\(S\)/);
  assert.throws(()=>t.normalize({company:'Sample',role:'Intern',url:'https://u:secret@example.com'}),/without credentials/);
  assert(t.csv([t.normalize({company:'=SUM(1,2)',role:'Intern'})]).includes('"\'=SUM'));
});

test('demo examples are fictional, actionable, and date-relative',()=>{
  const rows=t.examples();
  assert(rows.length >= 4);
  assert(rows.every(row => row.company.includes('(sample)')));
  assert(rows.some(row => t.due(row)));
});

test('the student to-do shows overdue, today, next seven days and ordinary actions',()=>{
  const date=new Date(2027,5,10,12,0,0);
  const row=(company,data={})=>t.normalize({company,role:'Intern',...data});
  const overdue=row('Older',{deadline:'2027-06-08'});
  const today=row('Today',{deadline:'2027-06-10'});
  const next=row('Later',{deadline:'2027-06-17'});
  const ordinary=row('Undated',{next_action:'Draft one question'});
  const future=row('Future',{deadline:'2027-06-18'});
  const done=row('Done',{deadline:'2027-06-07',action_completed:'2027-06-10'});
  const closed=row('Closed',{status:'Rejected',deadline:'2027-06-09',next_action:'Draft a question'});
  assert.deepEqual(t.upNext([overdue,today,next,ordinary,future,done,closed],date),
    {overdue:[overdue],today:[today],next:[next],anytime:[ordinary]});
  assert.equal(t.due(done,'2027-06-10'),false);
  assert.equal(t.hasOpenAction(future),true);
  assert.equal(t.hasOpenAction(closed),false);
});
test('done keeps dates, notes and action through reload/export; a new action resets it',()=>{
  const record=t.normalize({company:'Example',role:'Intern',deadline:'2027-06-10',
    next_action:'Reply to the recruiter',action_completed:'2027-06-10',notes:'Retain me'});
  assert.deepEqual(t.prepareImport(t.csv([record]),[]).added,[record]);
  assert.equal(t.afterEdit({...record,notes:'Edited'},record).action_completed,'2027-06-10');
  assert.equal(t.afterEdit({...record,next_action:'Prepare for the call'},record).action_completed,undefined);
  assert.equal(t.afterEdit({...record,deadline:'2027-06-11'},record).action_completed,undefined);
  assert.equal(record.deadline,'2027-06-10');
});

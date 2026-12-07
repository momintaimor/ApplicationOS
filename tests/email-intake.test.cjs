const {test} = require('node:test');
const assert = require('node:assert/strict');
const {parse,apply} = require('../docs/email-intake.js');
const confirmation='Subject: Application confirmation: Software Intern at Example Labs\n\nThank you for applying for the Software Intern position at Example Labs.';
const assessment='Subject: Assessment: Software Intern at Example Labs\n\nPlease complete the assessment by June 11, 2027.';
const interview='Subject: Interview invitation: Software Intern at Example Labs\n\nWe’d like to schedule your interview on June 14, 2027.';
test('reviewed confirmation, assessment, and interview use one record',()=>{
  const first=parse(confirmation);
  assert.equal(first.company,'Example Labs');
  assert.equal(first.role,'Software Intern');
  assert.equal(first.status,'Applied');
  let record={...apply(null,first).record,id:'saved-identity',notes:'My private note',url:'https://example.com/job/123'};
  const second=parse(assessment);
  assert.equal(second.company,first.company);
  assert.equal(second.role,first.role);
  assert.equal(second.status,'Assessment');
  assert.equal(second.deadline,'2027-06-11');
  assert.equal(apply(record,second).record.deadline,'');
  record=apply(record,{...second,useDeadline:true}).record;
  const third=parse(interview);
  assert.equal(third.status,'Interview');
  assert.equal(third.deadline,'');
  record=apply(record,third).record;
  assert.equal(record.id,'saved-identity');
  assert.equal(record.notes,'My private note');
  assert.equal(record.url,'https://example.com/job/123');
  assert.equal(record.deadline,'2027-06-11');
  assert.equal(record.status,'Interview');
  assert.equal(apply(record,first).keptStatus,true);
  assert.equal(apply(record,first).record.status,'Interview');
});
test('common ATS thanks and receipt wording has explicit company and role',()=>{
  const output=parse('Subject: Thank you for applying\n\nThank you for applying to Example Labs! We have received your application for the Software Intern position.');
  assert.equal(output.company,'Example Labs');
  assert.equal(output.role,'Software Intern');
  assert.equal(output.status,'Applied');
});
test('uncertain dates and competing signals stay unset',()=>{
  for (const text of ['Deadline: 06/07/2027','Deadline: June 7 or June 8, 2027\nDeadline: June 7, 2027','Deadline: June 7','Deadline: 2027-02-30']) {
    const preview=parse('Subject: Assessment\n'+text);
    assert.equal(preview.deadline,'');
    assert.match(preview.warnings.join(' '),/ambiguous/);
  }
  assert.equal(parse('Deadline: June 7, 2027\nDeadline: June 9, 2027').deadline,'');
  const preview=parse('Subject: Interview invitation\nWe will not be moving forward with your application.');
  assert.equal(preview.status,''); assert.match(preview.warnings.join(' '),/competing/);
});
test('malformed, unrelated, oversized, or forwarded content is not inferred',()=>{
  assert.throws(()=>parse(' '),/Paste/);
  assert.throws(()=>parse('x'.repeat(20001)),/20,000/);
  const unknown=parse('From: Someone <recruiter@unknown.example>\nSubject: Coffee\nSomething else.\n--\nCompany: Not Our Search');
  assert.equal(unknown.company,'');assert.equal(unknown.role,'');assert.equal(unknown.status,'');
  const conflict=parse('Company: A\nCompany: B\nRole: Candidate');
  assert.equal(conflict.company,'');
  assert.equal(conflict.role,'Candidate');
});
test('privacy: raw message and headers are not retained in any saved record',()=>{
  const source=confirmation+'\n\nDo not retain this raw marker.\nFrom: private@example.test';
  const draft=parse(source);
  assert.deepEqual(Object.keys(draft),['company','role','status','deadline','nextAction','warnings']);
  const {record}=apply(null,draft);
  assert.equal(record.notes,'');
  const output=JSON.stringify(record);
  assert(!output.includes('raw marker'));
  assert(!output.includes('private@example.test'));
});

test('suggested next action is separately editable and opt-in',()=>{
  const suggestion=parse(assessment);
  assert.equal(suggestion.nextAction,'Complete the assessment');
  const existing={...apply(null,parse(confirmation)).record,id:'stable',next_action:'Read the original instructions',deadline:'2027-06-12',notes:'Keep this'};
  const defaultResult=apply(existing,suggestion).record;
  assert.equal(defaultResult.next_action,existing.next_action);
  assert.equal(defaultResult.deadline,existing.deadline);
  assert.equal(defaultResult.status,'Assessment');
  const edited=apply({...existing,action_completed:'2027-06-03'},{...suggestion,nextAction:'Complete section two and send',useAction:true}).record;
  assert.equal(edited.next_action,'Complete section two and send');
  assert.equal(edited.deadline,existing.deadline);
  assert.equal(edited.notes,existing.notes);
  assert.equal(edited.action_completed,undefined);
  assert.equal(parse(interview).nextAction,'Reply to confirm the interview and prepare');
});

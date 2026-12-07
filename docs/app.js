(() => {
  'use strict';
  const M = window.Tracker, KEY = 'applicationos.portable.v1';
  const $ = id => document.getElementById(id);
  const editor = $('editor'), form = $('record');
  let rows = [], editing = null, volatile = false, unreadable = false, undo = null;
  const uid = () => globalThis.crypto?.randomUUID?.() ?? Date.now().toString(36)+Math.random().toString(36).slice(2);
  function inform(text, error = false) {
    const n = error ? $('error') : $('notice');
    n.textContent = text; n.hidden = !text;
    const other = error ? $('notice') : $('error'); other.hidden = true;
  }
  try {
    const raw = localStorage.getItem(KEY);
    if (raw !== null) {
      unreadable = true;
      rows = JSON.parse(raw).map(r => ({...M.normalize(r),id:String(r.id),demo:r.demo===true}));
      unreadable = false;
    }
  } catch {
    volatile = true;
    inform(unreadable ? 'Saved data could not be read. The original data will not be overwritten; new records are temporary. Export anything new before leaving.' : 'Browser storage is unavailable. Records will be temporary; export them before leaving.',true);
  }
  function save(next) {
    if (unreadable) { rows = next; render(); return; }
    try { localStorage.setItem(KEY, JSON.stringify(next)); volatile = false; }
    catch { volatile = true; }
    rows = next; render();
  }
  const say = text => inform(volatile ? text+' Browser storage is unavailable; export before leaving.' : text);
  function node(tag,text,cls) {
    const n = document.createElement(tag);
    if (text) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  }
  function option(select,value) {
    const n = node('option',value); n.value = value; select.append(n);
  }
  for (const s of M.statuses) { option($('filter'),s); option(form.elements.status,s); }
  const priority = [['overdue','Overdue'],['today','Due today'],['next','Next 7 days'],['anytime','No deadline']];
  function setDone(id, completed) {
    const r = rows.find(item=>item.id===id);
    if (!r || (completed && !M.hasOpenAction(r))) return;
    const updated = {...r};
    if (completed) {
      updated.action_completed=M.today();
      undo={id,action:r.next_action,deadline:r.deadline,date:updated.action_completed};
    } else {
      delete updated.action_completed; undo=null;
    }
    save(rows.map(item=>item.id===id ? updated : item));
    if (completed) $('undoDone').focus();
    else $('nextTitle').focus();
  }
  $('undoDone').addEventListener('click',()=>{
    if (!undo) return;
    const r = rows.find(item=>item.id===undo.id);
    if (r && r.action_completed===undo.date && r.next_action===undo.action && r.deadline===undo.deadline) setDone(r.id,false);
    else {undo=null;render();$('nextTitle').focus();}
  });
  $('moreActions').addEventListener('click',()=>{
    $('search').value='';$('filter').value='';$('view').value='next';render();$('view').focus();
  });
  function taskButton(label,r,callback,cls='secondary') {
    const button=node('button',label,cls);
    button.type='button';
    button.setAttribute('aria-label',label+' for '+r.role+' at '+r.company);
    button.addEventListener('click',callback);
    return button;
  }
  function renderActions() {
    const groups=M.upNext(rows), allCount=rows.filter(M.hasOpenAction).length;
    const target=$('nextItems');
    target.replaceChildren();
    if (undo && !rows.some(r=>r.id===undo.id && r.action_completed===undo.date &&
        r.next_action===undo.action && r.deadline===undo.deadline)) undo=null;
    $('undoAction').hidden=!undo;
    $('undoText').textContent=undo ? 'Action marked done. The application and due date were kept.' : '';
    let shown=0;
    for (const [key,title] of priority) {
      if (shown>=6) break;
      const group=groups[key].slice(0,6-shown);
      if (!group.length) continue;
      const section=node('div','','next-group');section.append(node('h3',title));
      for (const r of group) {
        const body=node('div'), controls=node('div','','actions');
        const label=r.next_action || (r.status==='Saved' ? 'Review application deadline':'Review deadline');
        body.append(node('strong',label),node('p',r.company+' · '+r.role+(r.deadline?' · '+r.deadline:''),'meta'));
        controls.append(taskButton('Edit',r,()=>open(r)),taskButton('Done',r,()=>setDone(r.id,true),'primary'));
        const item=node('article','','task');item.append(body,controls);section.append(item);shown++;
      }
      target.append(section);
    }
    $('moreActions').hidden=allCount<=shown;
    if (!shown) target.append(node('p',allCount ?
      'Nothing due in the next seven days. See all open actions for later deadlines.' :
      'Nothing to do yet. Add a next action or due date to an application to see it here.','empty'));
  }
  const sort = (a,b) => (a.deadline || '9999').localeCompare(b.deadline || '9999') || a.company.localeCompare(b.company);
  function render() {
    renderActions();
    $('all').textContent = rows.length;
    $('active').textContent = rows.filter(r=>r.status !== 'Saved'&&!M.closed.has(r.status)).length;
    $('due').textContent = rows.filter(r=>M.due(r)).length;
    $('offers').textContent = rows.filter(r=>r.status==='Offer').length;
    const hasSamples = rows.some(r=>r.demo);
    $('clearDemo').hidden = !hasSamples; $('demoHint').hidden = hasSamples; $('demo').disabled = hasSamples;
    $('export').disabled = !rows.length;
    const keyword = $('search').value.trim().toLowerCase(), status = $('filter').value, view = $('view').value;
    const visible = rows.filter(r => (!status || r.status === status) &&
      (!keyword || [r.company,r.role,r.next_action,r.notes].some(t=>t.toLowerCase().includes(keyword))) &&
      (view === 'all' || (view === 'due' && M.due(r)) ||
       (view === 'next' && M.hasOpenAction(r)))).sort(sort);
    const target = $('items'); target.replaceChildren();
    if (!visible.length) {
      target.append(node('p',rows.length?'No applications match this view.':'No applications yet. Add one, import a CSV, or try the sample data.','empty'));
    }
    for (const r of visible) {
      const article = node('article','','item');
      const summary = node('div');
      summary.append(node('h3',r.role),node('p',r.company,'company'));
      const badge = node('div','','badge'); badge.append(node('span',r.status,'status')); summary.append(badge);
      const next = node('div','','next');
      if (r.next_action) next.append(node('strong',r.next_action));
      if (r.action_completed) {
        next.append(node('p','Action done · '+r.action_completed,'meta complete-label'));
        if (!M.closed.has(r.status)) next.append(taskButton('Reopen action',r,()=>setDone(r.id,false),'link'));
      }
      if (r.deadline) next.append(node('p',(M.due(r)?(r.deadline===M.today()?'Due today · ':'Overdue · '):'Due · ')+r.deadline,'meta'+(M.due(r)?' urgent':'')));
      if (r.notes) next.append(node('p',r.notes,'notes'));
      if (r.url) {
        const a = node('a','Job posting'); a.href = r.url; a.rel = 'noopener noreferrer'; a.target = '_blank'; next.append(a);
      }
      const edit = node('button','Edit','secondary edit'); edit.type = 'button'; edit.setAttribute('aria-label','Edit '+r.role+' at '+r.company); edit.addEventListener('click',()=>open(r));
      article.append(summary,next,edit); target.append(article);
    }
  }
  function open(r) {
    editing = r?.id ?? null; form.reset(); $('formError').hidden = true; $('editorTitle').textContent = r ? 'Edit application' : 'Add application';
    $('delete').hidden = !r; $('delete').textContent = 'Delete record'; $('delete').dataset.confirm = 'no';
    for (const field of M.fields) if (r) form.elements[field].value = r[field];
    editor.showModal(); form.elements.company.focus();
  }
  $('new').addEventListener('click',()=>open());
  $('cancel').addEventListener('click',()=>editor.close());
  $('delete').addEventListener('click',()=>{
    if ($('delete').dataset.confirm !== 'yes') { $('delete').textContent = 'Confirm deletion'; $('delete').dataset.confirm = 'yes'; return; }
    save(rows.filter(r=>r.id!==editing)); editor.close(); say('Application removed.');
  });
  form.addEventListener('submit',event=>{
    event.preventDefault();
    try {
      const record = M.normalize(Object.fromEntries(new FormData(form)));
      if (M.duplicate(rows,record,editing)) throw Error('This posting is already tracked. For different postings with the same title, include each posting’s link.');
      const prior = rows.find(r=>r.id===editing);
      const next = {...M.afterEdit(record,prior),id:editing ?? uid(),demo:prior?.demo===true};
      save(prior ? rows.map(r=>r.id===editing?next:r) : [...rows,next]);
      $('search').value=''; $('filter').value=''; $('view').value='all'; render();
      editor.close(); $('new').focus(); say(prior?'Application updated.':'Application added.');
    } catch(e) { $('formError').textContent = e.message; $('formError').hidden = false; }
  });
  for (const id of ['filter','view','search']) $(id).addEventListener('input',render);
  $('demo').addEventListener('click',()=>{
    const draft = M.examples().filter(r=>!M.duplicate(rows,r));
    save([...rows,...draft.map(r=>({...r,id:uid(),demo:true}))]); say(draft.length ? 'Sample data added. It is clearly marked and can be removed anytime.' : 'These sample applications already exist.');
  });
  $('clearDemo').addEventListener('click',()=>{save(rows.filter(r=>!r.demo));say('Sample records removed. Your applications were kept.');});
  $('import').addEventListener('click',()=>$('file').click());
  $('file').addEventListener('change',async()=>{
    const file = $('file').files[0]; $('file').value = ''; if (!file) return;
    $('importErrors').hidden = true; $('badRows').replaceChildren();
    try {
      if (file.size > 2_000_000) throw Error('Use a CSV file under 2 MB.');
      const result = M.prepareImport(await file.text(),rows);
      if (result.added.length) save([...rows,...result.added.map(r=>({...r,id:uid(),demo:false}))]);
      say(`Imported ${result.added.length}. Skipped ${result.duplicates} duplicates and ${result.errors.length} invalid rows.`);
      if (result.errors.length) {
        $('importErrors').hidden = false;
        $('badRows').append(...result.errors.slice(0,30).map(e=>node('li',e)));
        if (result.errors.length > 30) $('badRows').append(node('li','Only the first 30 errors are shown.'));
      }
    } catch(e) { inform(e.message,true); }
  });
  $('export').addEventListener('click',()=>{
    const uri = URL.createObjectURL(new Blob([M.csv(rows)],{type:'text/csv;charset=utf-8'}));
    const a = node('a'); a.href = uri; a.download = 'applicationos-'+M.today()+'.csv'; document.body.append(a); a.click(); a.remove();
    setTimeout(()=>URL.revokeObjectURL(uri),1000); inform('CSV exported.');
  });
  // A small in-memory bridge. The email dialog can commit only a reviewed record.
  window.ApplicationOSRecords = {
    list: () => rows.map(r=>({...r})),
    commit: (record, message) => {
      const prior = rows.find(r=>r.id===record.id);
      if (record.id && !prior) throw Error('This record is no longer available.');
      const key = value => value.trim().replace(/\s+/g,' ').toLowerCase();
      const matchingTitle = rows.some(r=>key(r.company)===key(record.company) && key(r.role)===key(record.role));
      if (!prior && (matchingTitle || M.duplicate(rows, record))) {
        throw Error('An application with that company and role already exists. Choose it from the destination list.');
      }
      const next = {...record,id:prior?.id ?? uid(),demo:prior?.demo===true};
      save(prior ? rows.map(r=>r.id===prior.id?next:r) : [...rows,next]);
      $('search').value=''; $('filter').value=''; $('view').value='all'; render();
      say(message);
    }
  };
  render();
})();

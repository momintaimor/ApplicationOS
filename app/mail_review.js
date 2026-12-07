(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const statuses=['Saved','Applied','Assessment','Interview','Offer','Rejected','Withdrawn'];
  const A='/api/mail-review';
  let applications=[], busy=false;
  const norm=value=>value.trim().replace(/\s+/g,' ').toLowerCase();
  const el=(tag,text,cls) => {const n=document.createElement(tag); if(text)n.textContent=text;if(cls)n.className=cls;return n;};
  const opt=(name,value)=>{const n=el('option',name);n.value=value;return n;};
  function show(text,msgType='notice'){
    const chosen=$(msgType), other=$(msgType==='notice'?'error':'notice');
    chosen.textContent=text;chosen.hidden=!text;other.hidden=true;
  }
  async function api(path, data) {
    const options={cache:'no-store'};
    if (data!==undefined) Object.assign(options,{method:'POST',headers:{'Content-Type':'application/json','X-ApplicationOS-Local':'1'},body:JSON.stringify(data)});
    const response=await fetch(path,options);
    const result=await response.json();
    if(!response.ok) throw Error(typeof result.detail==='string'?result.detail:'The request could not be completed.');
    return result;
  }
  async function refresh() {
    const [items,apps]=await Promise.all([api(A+'/items'),api('/api/applications')]);
    applications=apps;
    const target=$('queue');target.replaceChildren();
    if(!items.length) target.append(el('p','No suggestions waiting. Load sample mail to try reviewing an application.','panel'));
    for(const item of items) target.append(card(item));
  }
  function label(name, input, cls) {const tag=el('label',name,cls);tag.append(input);return tag;}
  function card(item) {
    const root=el('article','','card');
    const titled=[item.company,item.role].filter(Boolean).join(' · ') || 'Company or role needs review';
    const message=el('p',`Suggested status: ${item.status} · Received ${item.received}`,'small');
    root.append(el('span',item.source==='sample'?'Fictional sample':'Gmail metadata','pill'),el('h3',titled),message);
    const form=el('form'); form.className='fields'; form.autocomplete='off';
    const target=el('select'); target.required=true;target.append(opt('Choose an application…',''));
    const matches = a => item.company && item.role && norm(a.company)===norm(item.company) && norm(a.role)===norm(item.role);
    const candidates=applications.filter(matches), others=applications.filter(a=>!matches(a));
    const group=el('optgroup');group.label='Possible exact matches';
    const appendOption=(n,a)=>n.append(opt(`${a.company} · ${a.role} (${a.status})`,String(a.id)));
    candidates.forEach(a=>appendOption(group,a));
    if(candidates.length)target.append(group);
    target.append(opt('Create a new application','new'));
    others.forEach(a=>appendOption(target,a));
    const status=el('select');status.append(opt('Keep current status / Saved for new',''));
    statuses.forEach(s=>status.append(opt(s,s)));status.value=item.status;
    const company=el('input'),role=el('input');
    company.value=item.company;role.value=item.role;company.maxLength=150;role.maxLength=150;
    const companyLabel=label('Company',company), roleLabel=label('Role',role);
    companyLabel.hidden=true;roleLabel.hidden=true;
    const current=el('p','','small full');current.hidden=true;
    target.addEventListener('change',()=>{
      const isNew=target.value==='new', app=applications.find(a=>String(a.id)===target.value);
      companyLabel.hidden=!isNew;roleLabel.hidden=!isNew;company.required=isNew;role.required=isNew;
      current.hidden=!app;
      current.textContent=app?`Current: ${app.status}. Notes, posting link and deadline stay unchanged.`:'';
    });
    const approve=el('button','Approve and save','primary'), dismiss=el('button','Dismiss');
    dismiss.type='button';
    const tools=el('div','','tools full');tools.append(approve,dismiss);
    form.append(label('Application to update',target,'full'),current,companyLabel,roleLabel,label('Status after review',status,'full'),tools);
    form.addEventListener('submit',e=>{
      e.preventDefault();
      const draft={target:target.value==='new'?'new':'existing',status:status.value||null};
      if(draft.target==='new') Object.assign(draft,{company:company.value,role:role.value});
      else {
        const app=applications.find(a=>String(a.id)===target.value);
        if(!app) {show('Choose an application first.','error');return;}
        Object.assign(draft,{application_id:app.id,expected_status:app.status});
      }
      run(async()=>{await api(A+'/'+item.id+'/review',draft);await refresh();show('Reviewed update saved.');});
    });
    dismiss.addEventListener('click',()=>run(async()=>{
      await api(A+'/'+item.id+'/review',{target:'dismiss'});await refresh();show('Suggestion dismissed. No application changed.');
    }));
    root.append(form);return root;
  }
  async function run(work) {
    if(busy)return;
    busy=true;
    for(const b of document.querySelectorAll('button')) b.disabled=true;
    try{await work();}catch(e){show(e.message,'error');}
    finally{busy=false;for(const b of document.querySelectorAll('button')) b.disabled=false;}
  }
  async function importFrom(path, data) {
    const result=await api(A+path,data);
    await refresh();
    show(`Queued ${result.added}; already seen ${result.existing}; skipped ${result.skipped}.`);
  }
  $('samples').addEventListener('click',()=>run(()=>importFrom('/samples',{})));
  $('refresh').addEventListener('click',()=>run(async()=>{await refresh();show('Queue refreshed.');}));
  $('gmail').addEventListener('submit',e=>{
    e.preventDefault();
    const form=new FormData(e.currentTarget);
    run(()=>importFrom('/gmail',{label:form.get('label'),days:Number(form.get('days')),limit:Number(form.get('limit'))}));
  });
  run(refresh);
})();

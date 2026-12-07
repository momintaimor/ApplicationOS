(() => {
  'use strict';
  const M = window.Tracker, intake = window.EmailIntake, rows = window.ApplicationOSRecords;
  const $ = id => document.getElementById(id);
  const dialog = $('emailDialog'), form = $('emailForm');
  const example = 'Subject: Application confirmation: Software Intern at Example Labs\n\nThank you for applying for the Software Intern position at Example Labs.';
  const option = (text,value) => { const el = document.createElement('option'); el.value=value;el.textContent=text;return el; };
  for (const status of M.statuses) $('emailStatus').append(option(status,status));
  const tidy = value => value.trim().replace(/\s+/g,' ').toLowerCase();
  function error(text='') { $('emailError').textContent=text;$('emailError').hidden=!text; }
  function clear() {
    form.reset(); $('emailTarget').replaceChildren(option('Choose a destination…',''));
    $('emailWarnings').replaceChildren(); $('emailWarnings').hidden=true;
    $('emailCurrent').textContent=''; $('emailCurrent').hidden=true;
    $('emailPaste').hidden=false; $('emailReview').hidden=true;
    $('emailText').value=''; error();
  }
  function selectDestination() {
    const id = $('emailTarget').value;
    const existing = rows.list().find(r=>r.id===id);
    $('emailCompany').disabled=Boolean(existing);
    $('emailRole').disabled=Boolean(existing);
    $('emailCurrent').hidden=!existing;
    $('emailCurrent').textContent=existing ? `Current status: ${existing.status}. Existing deadline: ${existing.deadline || 'none'}. Only an explicitly approved date can replace it. Current next action: ${existing.next_action || 'none'}. An earlier status will not replace a later one.` : '';
    $('emailUseDeadline').checked=false; $('emailUseAction').checked=false;
    error();
  }
  $('emailImport').addEventListener('click',()=>{clear();dialog.showModal();$('emailText').focus();});
  $('emailClose').addEventListener('click',()=>dialog.close());
  dialog.addEventListener('close',clear);
  $('emailExample').addEventListener('click',()=>{$('emailText').value=example;$('emailText').focus();});
  $('emailBack').addEventListener('click',()=>{clear();$('emailText').focus();});
  $('emailTarget').addEventListener('change',selectDestination);
  $('emailAnalyze').addEventListener('click',()=>{
    error();
    try {
      const preview = intake.parse($('emailText').value);
      $('emailText').value='';
      $('emailCompany').value=preview.company; $('emailRole').value=preview.role;
      $('emailStatus').value=preview.status; $('emailDeadline').value=preview.deadline; $('emailAction').value=preview.nextAction;
      for (const warning of preview.warnings) {
        const item=document.createElement('li');item.textContent=warning;$('emailWarnings').append(item);
      }
      $('emailWarnings').hidden=!preview.warnings.length;
      const records = rows.list();
      const isMatch = r => preview.company && preview.role &&
        tidy(r.company)===tidy(preview.company) && tidy(r.role)===tidy(preview.role);
      const suggested = records.filter(isMatch);
      $('emailTarget').replaceChildren(option('Choose a destination…',''));
      if (suggested.length) {
        const group = document.createElement('optgroup');group.label='Possible matches (review before choosing)';
        for (const r of suggested) group.append(option(r.company+' · '+r.role+' ('+r.status+')',r.id));
        $('emailTarget').append(group);
      }
      $('emailTarget').append(option('Create a new application','new'));
      for (const r of records.filter(r=>!isMatch(r))) $('emailTarget').append(option(r.company+' · '+r.role+' ('+r.status+')',r.id));
      selectDestination();
      $('emailPaste').hidden=true; $('emailReview').hidden=false; $('emailTarget').focus();
    } catch(e) { error(e.message); }
  });
  form.addEventListener('submit',e=>{
    e.preventDefault(); error();
    if ($('emailReview').hidden) return;
    try {
      const id = $('emailTarget').value;
      if (!id) throw Error('Choose a destination.');
      const record = rows.list().find(r=>r.id===id);
      if (id!=='new' && !record) throw Error('The chosen record is no longer available.');
      const useDeadline=$('emailUseDeadline').checked, deadline=$('emailDeadline').value;
      if (useDeadline && !deadline) throw Error('Enter a reviewed date, or uncheck the deadline option.');
      const useAction=$('emailUseAction').checked, nextAction=$('emailAction').value.trim();
      if (useAction && !nextAction) throw Error('Enter a reviewed next action, or uncheck the action option.');
      const {record:next,keptStatus} = intake.apply(record,{company:$('emailCompany').value,role:$('emailRole').value,
        status:$('emailStatus').value,deadline,useDeadline,nextAction,useAction});
      rows.commit(next,keptStatus?'Record kept its later or closed status.':record?'Reviewed email update saved.':'Application created from reviewed email.');
      dialog.close(); $('emailImport').focus();
    } catch(e) { error(e.message); }
  });
})();

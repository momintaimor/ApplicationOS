/* ApplicationOS portable edition. All records stay in this browser. */
((root) => {
  'use strict';
  const fields = ['company','role','status','url','applied','deadline','next_action','notes'];
  const csvFields = [...fields,'action_completed'];
  const statuses = ['Saved','Applied','Assessment','Interview','Offer','Rejected','Withdrawn'];
  const closed = new Set(['Offer','Rejected','Withdrawn']);
  const clean = value => String(value ?? '').trim();
  const tokenize = text => clean(text).replace(/\s+/g, ' ').toLowerCase();
  const today = (d = new Date()) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0,10);
  const offsetDay = (n, d = new Date()) => { const day = new Date(d); day.setDate(day.getDate() + n); return today(day); };
  function normalize(input) {
    const r = Object.fromEntries(fields.map(k => [k, clean(input[k])]));
    if (!r.company || !r.role) throw Error('Company and role are required.');
    r.status ||= 'Saved';
    if (!statuses.includes(r.status)) throw Error('Choose a recognized status.');
    if (r.url) {
      let u; try { u = new URL(r.url); } catch { throw Error('Enter a full web URL.'); }
      if (!['https:','http:'].includes(u.protocol) || u.username || u.password) throw Error('Use an HTTP(S) link without credentials.');
      r.url = u.href;
    }
    const completed = clean(input.action_completed);
    if (completed && (r.next_action || r.deadline)) r.action_completed = completed;
    for (const key of ['applied','deadline','action_completed']) {
      const date = r[key];
      if (date && (!/^\d{4}-\d\d-\d\d$/.test(date) ||
          new Date(date+'T00:00:00Z').toJSON()?.slice(0,10) !== date)) throw Error('Dates must be valid YYYY-MM-DD dates.');
    }
    for (const [key, max] of Object.entries({company:150,role:150,url:2048,next_action:500,notes:5000})) {
      if (r[key].length > max) throw Error(key.replace('_',' ')+' is longer than '+max+' characters.');
    }
    return r;
  }
  function urlKey(url) {
    const u = new URL(url);
    const host = u.hostname.toLowerCase().replace(/^www\./,'');
    const path = u.pathname.replace(/\/+$/,'').replace(/\/apply$/,'') || '/';
    // Scope board IDs to their source. Keep semantic query parameters on other URLs.
    if (host.endsWith('.greenhouse.io')) {
      const match = path.match(/^\/([^/]+)\/jobs\/(\d+)$/);
      if (match) return 'greenhouse:'+match[1]+':'+match[2];
    }
    for (const service of ['lever.co','ashbyhq.com']) {
      if (host === 'jobs.'+service && /^\/[^/]+\/[a-f0-9-]{36}$/i.test(path)) return service+':'+path.toLowerCase();
    }
    for (const key of [...u.searchParams.keys()]) {
      if (/^utm_/i.test(key) || ['gh_src','lever-source','fbclid','gclid'].includes(key.toLowerCase())) u.searchParams.delete(key);
    }
    u.searchParams.sort();
    return host+(u.port && ':'+u.port)+path+u.search;
  }
  function duplicate(records, next, excluded) {
    const company = tokenize(next.company), role = tokenize(next.role);
    const key = next.url ? urlKey(next.url) : '';
    return records.find(r => (excluded === undefined || r.id !== excluded) && (
      r.url && key ? urlKey(r.url) === key :
      !r.url && !key && tokenize(r.company) === company && tokenize(r.role) === role
    ));
  }
  function parseCsv(text) {
    const input = text.replace(/^\uFEFF/,'');
    if (input.length > 2_000_000) throw Error('CSV exceeds the 2 MB character limit.');
    const rows = []; let row = [], cell = '', state = 0;
    const field = () => { row.push(cell); cell = ''; state = 0; };
    const line = () => { field(); if (row.some(x => x.trim())) rows.push(row); row = []; };
    for (let i = 0; i < input.length; i++) {
      const c = input[i];
      if (state === 1) {
        if (c === '"') { if (input[i+1] === '"') {cell += '"';i++;} else state = 2; }
        else cell += c;
      } else if (c === ',') field();
      else if (c === '\r' || c === '\n') { if (c === '\r' && input[i+1] === '\n') i++; line(); }
      else if (state === 2) throw Error('Unexpected characters after a quoted CSV field.');
      else if (c === '"') { if (cell) throw Error('Unexpected quote in a CSV field.'); state = 1; }
      else cell += c;
    }
    if (state === 1) throw Error('A CSV field was not closed.');
    if (cell || row.length || state === 2) line();
    if (rows.length > 5001) throw Error('Import at most 5,000 rows at a time.');
    const header = (rows.shift() || []).map(x => x.trim().toLowerCase());
    if (!header.includes('company') || !header.includes('role')) throw Error('CSV requires company and role columns.');
    if (new Set(header).size !== header.length) throw Error('CSV column names must not repeat.');
    return rows.map((values,i) => ({row:i+2, tooMany:values.length > header.length,
      input:Object.fromEntries(header.map((k,j) => [k,values[j] ?? '']))}));
  }
  function prepareImport(csv, records) {
    const result = {added:[], duplicates:0, errors:[]};
    for (const entry of parseCsv(csv)) {
      try {
        if (entry.tooMany) throw Error('Extra columns.');
        const row = normalize(entry.input);
        if (duplicate([...records,...result.added], row)) result.duplicates++;
        else result.added.push(row);
      } catch (e) { result.errors.push('Row '+entry.row+': '+e.message); }
    }
    return result;
  }
  // Stop spreadsheet formula evaluation. Avoid changing safe values or in-app notes.
  function csv(records) {
    const quote = text => {
      const safe = /^[\t\r\n ]*[=+\-@\t\r\n]/.test(text) ? "'"+text : text;
      return '"'+safe.replace(/"/g,'""')+'"';
    };
    return csvFields.join(',')+'\r\n'+records.map(r => csvFields.map(k=>quote(r[k] || '')).join(',')).join('\r\n')+'\r\n';
  }
  const hasOpenAction = r => !closed.has(r.status) && !r.action_completed && Boolean(r.deadline || r.next_action);
  function due(r, date = today()) {
    return hasOpenAction(r) && Boolean(r.deadline) && r.deadline <= date;
  }
  function upNext(records, date = new Date()) {
    const day = today(date), soon = offsetDay(7,date);
    const groups = {overdue:[],today:[],next:[],anytime:[]};
    for (const r of records) {
      if (!hasOpenAction(r)) continue;
      const due = r.deadline;
      const key = !due ? 'anytime' : due < day ? 'overdue' : due === day ? 'today' : due <= soon ? 'next' : '';
      if (key) groups[key].push(r);
    }
    for (const group of Object.values(groups)) group.sort((a,b)=>
      (a.deadline || '').localeCompare(b.deadline || '') || a.company.localeCompare(b.company));
    return groups;
  }
  function afterEdit(record, prior) {
    const next = {...record};
    if (prior && prior.action_completed && next.deadline === prior.deadline &&
        next.next_action === prior.next_action && (next.next_action || next.deadline)) {
      next.action_completed = prior.action_completed;
    } else {
      delete next.action_completed;
    }
    return next;
  }
  function examples() {
    return [
      {company:'Juniper Signal (sample)',role:'Product Engineer',status:'Interview',applied:offsetDay(-11),deadline:today(),next_action:'Practice the architecture walkthrough',notes:'Fictional example. Prepare one story about a trade-off.'},
      {company:'Fieldnote Labs (sample)',role:'Data Analyst',status:'Assessment',applied:offsetDay(-8),deadline:offsetDay(2),next_action:'Finish the take-home analysis',notes:'Fictional example. Leave time to check assumptions.'},
      {company:'Common Thread Studio (sample)',role:'Design Apprentice',status:'Applied',applied:offsetDay(-5),deadline:offsetDay(1),next_action:'Follow up with a portfolio link',notes:'Fictional example. One clear question beats a generic nudge.'},
      {company:'Alto Library (sample)',role:'IT Support Specialist',status:'Saved',deadline:offsetDay(6),next_action:'Tailor résumé to the posting',notes:'Fictional example. Highlight a troubleshooting example.'},
      {company:'Northglass Works (sample)',role:'Operations Coordinator',status:'Offer',applied:offsetDay(-17),next_action:'Review offer details',notes:'Fictional example.'},
    ].map(normalize);
  }
  const model = {fields,statuses,closed,today,normalize,duplicate,prepareImport,csv,due,hasOpenAction,upNext,afterEdit,examples};
  if (typeof module !== 'undefined') module.exports = model;
  else root.Tracker = model;
})(globalThis);

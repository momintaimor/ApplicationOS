/* Explicitly reviewed, browser-only recruitment email intake. */
((root) => {
  'use strict';
  const M = typeof module !== 'undefined' ? require('./tracker.js') : root.Tracker;
  const months = 'January February March April May June July August September October November December'.split(' ');
  const monthPattern = months.map(m => m.slice(0,3)+'(?:'+m.slice(3)+')?').join('|');
  const rank = ['Saved','Applied','Assessment','Interview','Offer'];
  const closing = new Set(['Rejected','Withdrawn']);
  const tidy = s => s.trim().replace(/\s+/g,' ');
  function parseDates(line) {
    const dates = [];
    const add = (y,m,d) => {
      const iso = [String(y),String(m).padStart(2,'0'),String(d).padStart(2,'0')].join('-');
      try { dates.push(M.normalize({company:'demo',role:'demo',deadline:iso}).deadline); }
      catch { dates.push(''); }
    };
    for (const [,y,m,d] of line.matchAll(/\b(20\d{2})-(\d{2})-(\d{2})\b/g)) add(y,m,d);
    const wordDay = new RegExp('\\b('+monthPattern+')\\.?\\s+(\\d{1,2})(?:st|nd|rd|th)?[,]?\\s+(20\\d{2})\\b','gi');
    for (const [,m,d,y] of line.matchAll(wordDay)) add(y,months.findIndex(x=>x.toLowerCase().startsWith(m.slice(0,3).toLowerCase()))+1,d);
    // Only accept slash dates without a locale assumption when the day is unmistakable.
    for (const [,a,b,y] of line.matchAll(/\b(\d{1,2})\/(\d{1,2})\/(20\d{2})\b/g)) {
      if (+a <= 12 && +b > 12) add(y,a,b);
      else if (+b <= 12 && +a > 12) add(y,b,a);
      else dates.push('');
    }
    return dates;
  }
  function parse(text) {
    if (typeof text !== 'string' || !text.trim()) throw Error('Paste a recruitment email first.');
    if (text.length > 20000) throw Error('Paste at most 20,000 characters.');
    const lines = text.split(/\r?\n/)
      .filter(s => !/^\s*>/.test(s))
      .slice(0,400);
    // Quoted replies and signatures can mention unrelated postings or dates.
    const stop = lines.findIndex(s => /^\s*(?:-{2,}\s*(?:forwarded|original) message|On .+wrote:|--\s*$)/i.test(s));
    const source = (stop < 0 ? lines : lines.slice(0,stop));
    const warnings = [];
    const pick = (values,label) => {
      const unique = [...new Map(values.map(tidy).filter(v=>v && v.length <= 150).map(v=>[v.toLowerCase(),v])).values()];
      if (unique.length > 1) warnings.push('Several '+label+' values were found; choose the correct one.');
      else if (!unique.length) warnings.push('No reliable '+label+' was found; fill it in if creating a record.');
      return unique.length === 1 ? unique[0] : '';
    };
    const companies=[], roles=[];
    for (const line of source) {
      const company = line.match(/^\s*(?:company|employer|organization):\s*(.+)\s*$/i);
      if (company) companies.push(company[1]);
      const role = line.match(/^\s*(?:job title|job|position|role):\s*(.+)\s*$/i);
      if (role) roles.push(role[1]);
      const subject = line.match(/^\s*subject:\s*(?:(?:application (?:received|confirmation)|(?:coding |technical )?assessment(?: invitation)?|interview (?:invitation|invite|request)|offer)\s*[:—–-]\s*)(.{2,120})\s+(?:at|@)\s+(.{2,120})\s*$/i);
      if (subject) { roles.push(subject[1]); companies.push(subject[2]); }
      const applied = line.match(/\b(?:thank(?:s| you) for applying|we (?:have )?received your application)\s+for\s+(?:the\s+)?(.{2,110}?)\s+(?:role |position )?(?:at|with)\s+([^.!?\n]{2,110})(?:[.!?]|$)/i);
      if (applied) { roles.push(applied[1]); companies.push(applied[2]); }
      const thanks = line.match(/\b(?:thank you|thanks) for applying to\s+([^.!?]{2,110})(?:[.!?]|$)/i);
      if (thanks) companies.push(thanks[1]);
      const received = line.match(/\b(?:we (?:have )?received your application|your application (?:was|has been) received)\s+for\s+(?:the\s+)?(.{2,110}?)\s+(?:role|position)(?:[.!?]|$)/i);
      if (received) roles.push(received[1]);
    }
    const body = source.filter(s => !/^\s*(?:from|to|cc|company|employer|organization|job title|job|position|role):/i.test(s)).join('\n');
    const advanced = [
      ['Assessment', /\b(?:assessment invitation|(?:invite|invitation)\b[^.!?\n]{0,90}\bassessment|(?:complete|submit|take)\b[^.!?\n]{0,65}\b(?:assessment|coding challenge|take-home))\b/i],
      ['Interview', /\b(?:interview (?:invitation|invite|request)|(?:schedule|arrange|invite you to|invitation to|confirm)\b[^.!?\n]{0,70}\b(?:an? |your )?interview|interview\s+(?:on|is scheduled))\b/i],
      ['Offer', /\b(?:offer of employment|(?:pleased|excited|delighted) to offer you|job offer letter)\b/i],
      ['Rejected', /\b(?:not (?:be )?(?:moving|move) forward with your application|will not be proceeding with your application|decided not to proceed with your application|not selected for (?:this|the) (?:role|position))\b/i],
      ['Withdrawn', /\b(?:your application (?:has been|was) withdrawn|confirmed your withdrawal)\b/i],
    ].filter(([,re])=>re.test(body)).map(([s])=>s);
    const confirmed = /\b(?:application (?:received|confirmation)|(?:thank you|thanks) for applying|received your application)\b/i.test(body);
    const unsure = advanced.length > 1;
    const status = advanced.length === 1 ? advanced[0] : !unsure && confirmed ? 'Applied' : '';
    if (unsure) warnings.push('The message contains competing status signals; choose the status yourself.');
    else if (!status) warnings.push('No reliable application status was found.');
    const dateLines = source.filter(s => /\b(?:deadline|due(?: date)?|(?:submit|complete|respond|reply|schedule)\b.{0,75}\b(?:by|no later than))\b/i.test(s));
    const candidates = dateLines.flatMap(parseDates);
    const distinct = new Set(candidates.filter(Boolean));
    const competingDates = dateLines.some(line => /\d[^.!?]{0,24}\bor\b[^.!?]{0,24}\d/i.test(line));
    const deadline = distinct.size === 1 && !candidates.includes('') && !competingDates ? [...distinct][0] : '';
    if (dateLines.length && !deadline) warnings.push('The deadline is ambiguous or missing a full date. Confirm it manually.');
    if (deadline) warnings.push('Verify the extracted deadline against the email before applying it.');
    const nextAction = status === 'Assessment' ? 'Complete the assessment' :
      status === 'Interview' ? 'Reply to confirm the interview and prepare' : '';
    return {company:pick(companies,'company'),role:pick(roles,'role'),status,deadline,nextAction,warnings};
  }
  function apply(existing, review) {
    if (!existing) return {record:M.normalize({company:review.company,role:review.role,
      status:review.status || 'Saved',applied:review.status==='Applied'?M.today():'',
      deadline:review.useDeadline ? review.deadline : '',next_action:review.useAction ? review.nextAction : ''}), keptStatus:false};
    const desired = review.status;
    const keeps = Boolean(desired && desired !== existing.status && (
      closing.has(existing.status) || (existing.status === 'Offer') ||
      (rank.includes(desired) && rank.indexOf(desired) < rank.indexOf(existing.status))
    ));
    const status = !desired || keeps ? existing.status : desired;
    const normalized = M.normalize({...existing,status,
      applied:existing.applied || (desired==='Applied' && !keeps ? M.today() : ''),
      deadline:review.useDeadline && review.deadline ? review.deadline : existing.deadline,
      next_action:review.useAction && review.nextAction ? review.nextAction : existing.next_action});
    const record = {...existing,...normalized};
    return {record:M.afterEdit(record,existing),keptStatus:keeps};
  }
  const api = {parse,apply};
  if (typeof module !== 'undefined') module.exports = api;
  else root.EmailIntake = api;
})(globalThis);

import re, base64, sqlite3
from html.parser import HTMLParser
from email.utils import parseaddr
from app.recruitment_db import DB_PATH, initialize

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.hidden=0
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.hidden+=1
    def handle_endtag(self, tag):
        if tag in ('script','style'): self.hidden=max(0,self.hidden-1)
    def handle_data(self, data):
        if not self.hidden: self.parts.append(data)

def body_text(payload):
    plain=[]; html=[]
    def walk(p):
        mime=p.get('mimeType',''); data=p.get('body',{}).get('data')
        if data and not p.get('filename') and mime in ('text/plain','text/html'):
            value=base64.urlsafe_b64decode(data+'='*(-len(data)%4)).decode('utf-8','replace')
            if mime=='text/plain': plain.append(value)
            else:
                parser=TextParser(); parser.feed(value); html.append(' '.join(parser.parts))
        for child in p.get('parts',[]): walk(child)
    walk(payload)
    return '\n'.join(plain or html)

RULES=[('Rejection',r'not (?:be )?moving forward|not selected|decided to pursue other candidates|will not be progressing|unable to offer you'),('Offer',r'pleased to offer|offer letter|employment offer'),('Assessment',r'hackerrank|codesignal|hirevue|coding assessment|online assessment|coding challenge|technical assessment|teaching demo'),('Interview',r'interview invitation|schedule (?:an|your) interview|interview availability|phone screen|invite you to interview'),('Confirmation',r'thank(?:s| you) for applying|application (?:received|submitted)|received your application'),('Recruiter',r'I am a recruiter|I.m a recruiter|reaching out about|would like to discuss your experience')]

def classify(subject, body):
    for text in (subject,body):
        for cat,pattern in RULES:
            if re.search(pattern,text,re.I): return cat
    return 'Unclassified'

def deadline(text):
    match=re.search(r'(?:deadline(?: is)?|due by|complete by|submit by|no later than)\s*:?\s*([^\n]{1,100})',text,re.I)
    return match.group(0).strip() if match else None

DOMAINS={'amazon.jobs':'Amazon','amazon.com':'Amazon','cloudflare.com':'Cloudflare','pdtpartners.com':'PDT Partners','sharkninja.com':'SharkNinja','idtech.com':'iD Tech','janestreet.com':'Jane Street','minervahumanoids.com':'Minerva Humanoids','westerndigital.com':'Western Digital','zotecpartners.com':'Zotec Partners','bedrockrobotics.com':'Bedrock Robotics'}

def employer(sender,subject):
    name,address=parseaddr(sender); domain=address.lower().split('@')[-1]
    for key,value in DOMAINS.items():
        if domain==key or domain.endswith('.'+key): return value
    m=re.search(r'(?:thank you|thanks) for applying to (.+)',subject,re.I)
    if m: return m.group(1).strip(' !.')
    if name and not re.search(r'no.?reply|notification|greenhouse|smartrecruiters|ashby|^careers$|^recruiting$',name,re.I):
        return re.sub(r'\s+(Hiring Team|Recruiting Team|Careers|Talent Acquisition)$','',name,flags=re.I).strip()
    return ''

def norm(value): return re.sub(r'[^a-z0-9]','',str(value).lower())

def propose(email, applications):
    company=employer(email['sender'],email['subject'])
    candidates=[a for a in applications if company and norm(a['company'])==norm(company)]
    exact=[a for a in candidates if a.get('role') and norm(a['role']) in norm(email['subject'])]
    return {'company':company,'candidates':exact or candidates,'reason':'Role in subject' if len(exact)==1 else 'Employer only; verify role' if candidates else 'No matching employer' if company else 'Employer unresolved'}

PROMO=('notifications.joinhandshake.com','updates-noreply@linkedin.com','seekr@projectbasta.com','notifications@us.greenhouse-jobs.com')

def sync():
    from app.gmail_retry import safe_execute
    from app.gmail_sync import get_service
    initialize(); service=get_service(); page=None; added=updated=skipped=0
    while True:
        result=safe_execute(service.users().messages().list(userId='me',q='newer_than:7d -in:sent {application assessment interview internship recruiter hackerrank codesignal hirevue offer}',maxResults=100,pageToken=page))
        for item in result.get('messages',[]):
            data=safe_execute(service.users().messages().get(userId='me',id=item['id'],format='full'))
            headers={h['name'].lower():h['value'] for h in data['payload']['headers']}; sender=headers.get('from',''); subject=headers.get('subject',''); snippet=data.get('snippet','')
            if 'SENT' in data.get('labelIds',[]) or any(p in sender.lower() for p in PROMO): skipped+=1; continue
            body=body_text(data['payload']) or snippet; category=classify(subject,body)
            if category=='Unclassified': skipped+=1; continue
            with sqlite3.connect(DB_PATH) as conn:
                old=conn.execute('SELECT 1 FROM recruitment_emails WHERE gmail_id=?',(item['id'],)).fetchone()
                conn.execute("INSERT INTO recruitment_emails(gmail_id,sender,subject,category,received_at,snippet,deadline) VALUES(?,?,?,?,?,?,?) ON CONFLICT(gmail_id) DO UPDATE SET category=excluded.category,deadline=excluded.deadline",(item['id'],sender,subject,category,headers.get('date',''),snippet,deadline(body)))
                if old: updated+=1
                else: added+=1
        page=result.get('nextPageToken')
        if not page: break
    return {'new':added,'existing':updated,'skipped':skipped}


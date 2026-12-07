"""Limited-metadata import and explicit review for the localhost app."""
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import re

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.intelligence import DOMAINS

PATTERNS = (
    ("Applied", r"^(?:re:\s*)?(?:application (?:received|confirmation|submitted)|thank(?:s| you) for applying|we received your application)"),
    ("Assessment", r"^(?:re:\s*)?(?:(?:(?:coding|technical|online) )?assessment(?: invitation)?|coding challenge|take.home assessment)(?:\s*[:–—-]|\s+for\b|$)"),
    ("Interview", r"^(?:re:\s*)?(?:interview (?:invitation|invite|request|availability|confirmation)|schedule (?:an|your) interview|phone screen invitation)"),
    ("Offer", r"^(?:re:\s*)?(?:offer of employment|job offer|employment offer|offer letter)"),
    ("Rejected", r"^(?:re:\s*)?(?:application (?:not selected|unsuccessful)|we (?:are |will )?not (?:be )?moving forward)"),
)
EXPLICIT = re.compile(r"^\s*(?:re:\s*)?(?:application (?:received|confirmation|submitted)|(?:(?:coding|technical|online) )?assessment(?: invitation)?|coding challenge|interview (?:invitation|invite|request|confirmation)|phone screen invitation|job offer|offer of employment|offer letter|application (?:not selected|unsuccessful))\s*[:–—-]\s*(.{2,150}?)\s+(?:at|@)\s+(.{2,150})\s*$",re.I)
THANKS = re.compile(r"^thank(?:s| you) for applying to\s+([^.!?]{2,150})[.!?]?\s*$",re.I)
LABEL_ID = re.compile(r"Label_\d+$")
IDS = re.compile(r"^[A-Za-z0-9_-]{1,120}$")
EXCLUDED_LABELS = {'SENT','TRASH','SPAM','DRAFT'}
PROMO = re.compile(r'\b(?:newsletter|job alert|weekly digest|recommended jobs|hiring newsletter|jobs you might like|unsubscribe digest)\b',re.I)
RANK = {"Saved":0,"Applied":1,"Assessment":2,"Interview":3,"Offer":4}
CLOSED = {"Offer","Rejected","Withdrawn"}


def queue_model(base):
    class MailReview(base):
        __tablename__ = "mail_review_queue"
        id: Mapped[str] = mapped_column(String(64),primary_key=True)
        source: Mapped[str] = mapped_column(String(10))
        suggested_company: Mapped[str] = mapped_column(String(150),default="")
        suggested_role: Mapped[str] = mapped_column(String(150),default="")
        suggested_status: Mapped[str] = mapped_column(String(30))
        received: Mapped[datetime] = mapped_column(DateTime(timezone=True))
        state: Mapped[str] = mapped_column(String(12),default="pending",index=True)
        linked_id: Mapped[int | None]
    return MailReview


def infer(subject, sender):
    # Metadata stays in memory. Never retain the source subject, sender or body.
    subject = " ".join(subject.split())[:500]
    if PROMO.search(subject):
        return None
    statuses = [s for s,p in PATTERNS if re.search(p,subject,re.I)]
    if len(statuses) != 1:
        return None
    company=role=""
    pair=EXPLICIT.match(subject)
    if pair:
        role,company=(x.strip(" .!?") for x in pair.groups())
    elif (match:=THANKS.match(subject)):
        company=match.group(1).strip()
    else:
        from email.utils import parseaddr
        domain = parseaddr(sender)[1].rpartition("@")[2].lower()
        company = next((name for suffix,name in DOMAINS.items() if domain==suffix or domain.endswith("."+suffix)),"")
    return {"suggested_company":company,"suggested_role":role,"suggested_status":statuses[0]}


def suggestions(service, label, recency, limit, now=None):
    # Fetch only the exact chosen custom label and a bounded metadata window.
    now = now or datetime.now(UTC)
    if not (1 <= recency <= 30 and 1 <= limit <= 50):
        raise ValueError("Invalid mail fetch limits.")
    cutoff = now-timedelta(days=recency)
    labels = service.users().labels().list(userId="me",fields="labels(id,name,type)").execute().get("labels",[])
    label_ids = [item["id"] for item in labels if item.get("name")==label and item.get("type")=="user" and LABEL_ID.fullmatch(item.get("id",""))]
    if len(label_ids)!=1:
        raise ValueError("Use the exact name of one custom recruitment label, not a system mailbox.")
    label_id=label_ids[0]
    endpoint=service.users().messages()
    result=endpoint.list(userId="me",labelIds=[label_id],q=f"after:{int(cutoff.timestamp())} -in:sent",
                         maxResults=limit,includeSpamTrash=False,fields="messages/id").execute()
    prepared=[]; skipped=0; seen=set()
    for item in result.get("messages",[])[:limit]:
        message_id=item.get("id","")
        if not IDS.fullmatch(message_id) or message_id in seen:
            skipped+=1; continue
        seen.add(message_id)
        metadata=endpoint.get(userId="me",id=message_id,format="metadata",metadataHeaders=["From","Subject"],
                             fields="internalDate,labelIds,payload(headers)").execute()
        identifiers=metadata.get("labelIds",[])
        if label_id not in identifiers or EXCLUDED_LABELS.intersection(identifiers):
            skipped+=1; continue
        try: received=datetime.fromtimestamp(int(metadata["internalDate"])/1000,UTC)
        except (KeyError,ValueError,TypeError,OverflowError,OSError):
            skipped+=1;continue
        if received<cutoff or received>now+timedelta(minutes=5):
            skipped+=1;continue
        headers={x["name"].lower():x["value"] for x in metadata.get("payload",{}).get("headers",[])}
        candidate=infer(headers.get("subject",""),headers.get("from",""))
        if not candidate:
            skipped+=1;continue
        prepared.append(candidate | {"id":sha256(("gmail:"+message_id).encode()).hexdigest(),"source":"gmail","received":received})
    return prepared, skipped


def examples(now=None):
    now=now or datetime.now(UTC)
    subjects=["Application confirmation: Software Intern at Fictional Maple Lab",
              "Assessment invitation: Software Intern at Fictional Maple Lab",
              "Interview invitation: Software Intern at Fictional Maple Lab"]
    return [infer(subject,"") | {"id":sha256(f"sample:{i}".encode()).hexdigest(),
            "source":"sample","received":now-timedelta(days=3-i)} for i,subject in enumerate(subjects)]


def is_regression(old, desired):
    return old!=desired and (old in CLOSED or (old in RANK and desired in RANK and RANK[desired]<RANK[old]))

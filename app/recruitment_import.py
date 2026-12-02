from gmail_retry import safe_execute
from gmail_sync import get_service
from classifier import classify_email, extract_deadline
from recruitment_db import initialize, save_email, summary
def sync():
    initialize()
    service = get_service()
    query = (
        "newer_than:7d -in:sent "
        "{application assessment interview internship "
        "recruiter hackerrank codesignal hirevue}"
    )
    imported = 0
    skipped = 0
    duplicates = 0
    page_token = None
    while True:
        result = safe_execute(service.users().messages().list(
            userId="me",
            q=query,
            maxResults=100,
            pageToken=page_token)
        )
        for message in result.get("messages", []):
            data = safe_execute(service.users().messages().get(
                userId="me",
                id=message["id"],
                format="full")
            )
            headers = {
                h["name"].lower(): h["value"]
                for h in data["payload"]["headers"]
            }
            sender = headers.get("from", "")
            subject = headers.get("subject", "")
            date = headers.get("date", "")
            snippet = data.get("snippet", "")
            promotional = [
                "notifications.joinhandshake.com",
                "updates-noreply@linkedin.com",
                "seekr@projectbasta.com",
                "notifications@us.greenhouse-jobs.com"
            ]
            if "SENT" in data.get("labelIds", []):
                skipped += 1
                continue
            if any(p in sender.lower() for p in promotional):
                skipped += 1
                continue
            category = classify_email(subject, snippet)
            if category == "Unclassified":
                skipped += 1
                continue
            deadline = extract_deadline(snippet)
            saved = save_email(
                message["id"],
                sender,
                subject,
                category,
                date,
                snippet,
                deadline
            )
            if saved:
                imported += 1
                print(f"[{category}] {subject}")
            else:
                duplicates += 1
        page_token = result.get("nextPageToken")
        if not page_token:
            break
    print("\nSYNC COMPLETE")
    print("New emails:", imported)
    print("Duplicates:", duplicates)
    print("Skipped:", skipped)
    print("Database summary:", summary())
if __name__ == "__main__":
    sync()


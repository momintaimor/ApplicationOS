from gmail_sync import get_service
from classifier import classify_email, extract_deadline
def scan_inbox():
    service = get_service()
    result = service.users().messages().list(
        userId="me",
        q="newer_than:30d {application assessment interview internship recruiter hackerrank codesignal hirevue}",
        maxResults=100
    ).execute()
    messages = result.get("messages", [])
    counts = {}
    for message in messages:
        data = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()
        headers = {
            h["name"].lower(): h["value"]
            for h in data["payload"]["headers"]
        }
        subject = headers.get("subject", "")
        sender = headers.get("from", "")
        snippet = data.get("snippet", "")
        category = classify_email(subject, snippet)
        counts[category] = counts.get(category, 0) + 1
        if category == "Unclassified":
            continue
        deadline = extract_deadline(snippet)
        print("-" * 60)
        print("Category:", category)
        print("Subject:", subject)
        print("From:", sender)
        if deadline:
            print("Possible deadline:", deadline)
    print("\nRECRUITMENT SUMMARY")
    print("=" * 40)
    for category, count in counts.items():
        print(f"{category}: {count}")
if __name__ == "__main__":
    scan_inbox()

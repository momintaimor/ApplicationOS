
import os
from pathlib import Path
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

PRIVATE_DIR = Path(os.environ["LOCALAPPDATA"]) / "ApplicationOS"
TOKEN = PRIVATE_DIR / "token.json"


def get_service():
    credentials = Credentials.from_authorized_user_file(
        str(TOKEN), SCOPES
    )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        TOKEN.write_text(
            credentials.to_json(), encoding="utf-8"
        )

    return build("gmail", "v1", credentials=credentials)


def sync_emails():
    service = get_service()

    query = (
        'newer_than:30d {internship application '
        'assessment interview HackerRank CodeSignal '
        'HireVue recruiter recruiting}'
    )

    results = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=50
    ).execute()

    messages = results.get("messages", [])

    print(f"Found {len(messages)} potential recruitment emails")

    for message in messages:
        data = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="metadata",
            metadataHeaders=["Subject", "From", "Date"]
        ).execute()

        headers = {
            h["name"].lower(): h["value"]
            for h in data["payload"]["headers"]
        }

        print("-" * 60)
        print("From:", headers.get("from", ""))
        print("Subject:", headers.get("subject", ""))
        print("Date:", headers.get("date", ""))


if __name__ == "__main__":
    sync_emails()

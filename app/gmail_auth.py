
import os
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

PRIVATE_DIR = Path(os.environ["LOCALAPPDATA"]) / "ApplicationOS"
CREDENTIALS = PRIVATE_DIR / "credentials.json"
TOKEN = PRIVATE_DIR / "token.json"


def authenticate():
    print("Starting Gmail authentication...")

    flow = InstalledAppFlow.from_client_secrets_file(
        str(CREDENTIALS), SCOPES
    )

    credentials = flow.run_local_server(port=0)

    TOKEN.write_text(credentials.to_json(), encoding="utf-8")

    service = build("gmail", "v1", credentials=credentials)
    profile = service.users().getProfile(userId="me").execute()

    print("Gmail connected successfully!")
    print("Connected account:", profile["emailAddress"])


if __name__ == "__main__":
    authenticate()

"""Gmail service setup only; message selection is in the Mail review queue."""
import json

from app.gmail_auth import SCOPES, private_dir, store_token


def get_service():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    token = private_dir() / "token.json"
    if not token.is_file() or token.is_symlink():
        raise FileNotFoundError("No local Gmail authorization.")
    info = json.loads(token.read_text(encoding="utf-8"))
    if set(info.get("scopes") or []) != set(SCOPES):
        raise ValueError("Authorize with the local read-only Gmail setup.")
    credentials = Credentials.from_authorized_user_info(info, SCOPES)
    # Do not proceed with a token known to carry broader scopes.
    granted = credentials.granted_scopes or credentials.scopes or []
    configured = credentials.scopes or []
    if set(granted) != set(SCOPES) or set(configured) != set(SCOPES):
        raise ValueError("Authorize with the local read-only Gmail setup.")
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        if set(credentials.granted_scopes or credentials.scopes or []) != set(SCOPES):
            raise ValueError("Refreshed credentials do not have the expected read-only scope.")
        store_token(credentials.to_json())
    if not credentials.valid:
        raise ValueError("The local Gmail authorization is no longer valid.")
    return build("gmail", "v1", credentials=credentials, cache_discovery=False)


if __name__ == "__main__":
    raise SystemExit("Start ApplicationOS on localhost and open /mail-review to import a selected label.")

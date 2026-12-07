"""Set up optional read-only Gmail credentials for the local application."""
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def private_dir():
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    target = (root / "ApplicationOS").resolve()
    if target.is_relative_to(Path(__file__).resolve().parent.parent):
        raise ValueError("Gmail credentials must be kept outside the application checkout.")
    return target


def store_token(text):
    directory = private_dir()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(text)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(directory / "token.json")
    finally:
        temporary.unlink(missing_ok=True)


def authenticate():
    from google_auth_oauthlib.flow import InstalledAppFlow

    path = private_dir() / "credentials.json"
    if not path.is_file() or path.is_symlink():
        raise SystemExit(f"Place your Google Desktop OAuth client configuration at {path}")
    flow = InstalledAppFlow.from_client_secrets_file(str(path), SCOPES)
    credentials = flow.run_local_server(host="127.0.0.1", port=0)
    store_token(credentials.to_json())
    print("Gmail authorization saved locally. Open the local Mail review page to start a labeled import.")


if __name__ == "__main__":
    authenticate()

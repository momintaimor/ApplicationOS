# ApplicationOS

**A local-first tracker for an internship or job search.** See what you applied to, what changed, and who needs a follow-up without rebuilding the story from your inbox.

[Latest release: v0.3.0](https://github.com/momintaimor/ApplicationOS/releases/tag/v0.3.0) · [Test runs](https://github.com/momintaimor/ApplicationOS/actions)

## What it does

- Track companies, roles, statuses, deadlines, notes, and next actions in a filterable list or Kanban board.
- See overdue follow-ups, pipeline totals, and weekly application counts.
- Import and export records as CSV.
- Manually sync Gmail with optional **read-only** OAuth and review likely employer and application matches. The software does not send email or submit applications.

ApplicationOS uses a plain HTML/CSS/JavaScript interface, a FastAPI API, and SQLAlchemy with a local SQLite database.

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. The API docs are at http://127.0.0.1:8000/docs.

Run the tests with `python -m pytest -q` inside the virtual environment. A Dockerfile is included. PostgreSQL is configurable through `DATABASE_URL` but has not been integration-tested.

## Import a CSV

Use the columns `company,role,status,url,applied,deadline,next_action,notes`. Only company and role are required. Dates use `YYYY-MM-DD`. Duplicate company/role combinations are skipped regardless of case or surrounding whitespace. If there are two distinct postings with the same company and role, give them distinct role labels.

If upgrading from v0.1, stop the server and back up `applications.db` before replacing the source files.

## Optional Gmail setup (Windows)

1. Enable the Gmail API and create a Desktop OAuth client in Google Cloud Console.
2. Put its `credentials.json` in `%LOCALAPPDATA%\ApplicationOS`.
3. Run `python app/gmail_auth.py` and authorize read-only access.
4. Start the app, open `/intelligence`, and select **Sync Gmail**.

The import stores selected email information in local SQLite and suggests classifications, application matches, and possible deadlines. Review suggestions yourself. The sync is manual; there are no automatic deadline notifications.

## Privacy and scope

This is a single-user prototype without app authentication. **Run it on localhost and do not expose it to the public internet.** OAuth files and local databases are excluded from Git. Never commit your database, credentials, mailbox exports, or actual recruiting records. Use fictional records in public demos and screenshots.

## Roadmap

More reliable posting-ID duplicate detection, stronger suggestions and user-approved reminders, PostgreSQL integration testing and migrations, and authentication before any hosted deployment.

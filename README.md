# ApplicationOS

**A local-first tracker for an internship or job search.** See what you applied to, what changed, and who needs a follow-up without rebuilding the story from your inbox.

[FastAPI release: v0.3.0](https://github.com/momintaimor/ApplicationOS/releases/tag/v0.3.0) · [Test runs](https://github.com/momintaimor/ApplicationOS/actions)

## Portable edition: no install or account

**[Open ApplicationOS](https://applicationos-tracker.mattekiwi5.chatgpt.site)** in a modern browser, or download the repository ZIP, extract it, and open `docs/index.html`. **Try sample data** to explore a fictional pipeline, or **Add application** to start a real one. Use the **Due today or overdue** or **With a next step or due date** view to choose what to do next. Start with **Up next** for overdue work, today, the next seven days, and tasks without deadlines. Mark an action **Done** without deleting the application, action text or due date. Use **Undo** immediately or **Reopen action** later; changing the action or deadline reopens it. Edit any record to update its status, action, dates, or notes. Portable CSV backups include action completion; the FastAPI edition ignores that extra column and preserves the ordinary application fields.

The portable edition keeps records in this browser profile only using local storage. It has no backend, account, analytics, or inbox access. Records do not sync between devices, file paths, or hosting origins. If storage is unavailable (including some private/file browsing contexts), it warns that data is temporary; use **Export CSV** before leaving. Keep your export private: it includes the notes, actions, and job posting links you entered.

To move your existing tracker, export a CSV from the FastAPI edition, then use **Import CSV** in the portable edition. Blank status becomes **Saved**. Import does not overwrite records; it reports skipped duplicates and invalid rows. Import checks posting links (including supported Greenhouse/Lever/Ashby posting IDs) when both records have them, and normalized company + role when neither has a link. Two distinct requisitions can share a title. If one entry has no posting link, add it before reimporting to avoid a possible duplicate. The older FastAPI edition still treats identical company + role as a duplicate; use distinct role labels for multiple requisitions when importing back into that edition. Export neutralizes spreadsheet formulas by prefixing potentially active cells with an apostrophe.

Use **Import from email** to paste a recruiting message or load the fictional example. Review and edit the suggested status, next action, and date, then explicitly choose an existing application or create a new one. The app leaves uncertain fields blank, never automatically merges records, and will not move a record backwards. The existing next action and due date each change only if you opt in to the corresponding reviewed suggestion; notes and posting links stay intact. Pasted messages are parsed in the browser, cleared after review begins, and not stored or sent. This is not an inbox or Gmail connection.

Verify the portable edition with `node --test tests/*.test.cjs`. Its files are self-contained under `docs/` and can be served by any static host without deploying the FastAPI backend.

## Server edition (FastAPI + SQLite)

- Track companies, roles, statuses, deadlines, notes, and next actions in a filterable list or Kanban board.
- See overdue follow-ups, pipeline totals, and weekly application counts.
- Import and export records as CSV.
- Review fictional recruitment messages or manually import limited metadata from a specific Gmail label with optional **read-only** OAuth. The software does not send mail or submit applications.

ApplicationOS uses a plain HTML/CSS/JavaScript interface, a FastAPI API, and SQLAlchemy with a local SQLite database.

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. The API docs are at http://127.0.0.1:8000/docs.

Run the tests with `python -m pytest -q` inside the virtual environment. A Dockerfile is included. PostgreSQL is configurable through `DATABASE_URL` but has not been integration-tested.

## Import a CSV

Use the columns `company,role,status,url,applied,deadline,next_action,notes`. Only company and role are required. Dates use `YYYY-MM-DD`. Duplicate company/role combinations are skipped regardless of case or surrounding whitespace. If there are two distinct postings with the same company and role, give them distinct role labels.

If upgrading from v0.1, stop the server and back up `applications.db` before replacing the source files.

## Local Mail review, no Google account needed

Start the server using the command above and visit [Mail review](http://127.0.0.1:8000/mail-review). Click **Load fictional sample mail**. Review the first confirmation, choose **Create a new application**, and approve. Then select that existing record for the assessment and interview. The queue does not change your applications until you approve. The sample queue is idempotent; previously approved or dismissed samples will not come back. To rerun the demo from scratch, point `DATABASE_URL` at a new local SQLite file before starting the server (do not delete your real tracker). On Windows PowerShell, set `$env:DATABASE_URL = "sqlite:///applicationos-demo.db"` before starting it.

An existing application’s notes, posting link, action, and due date are preserved. The queue rejects a suggestion based on an outdated status or one that would move a record backwards. Linked items can also be acknowledged with **Keep current status**. No message data is included in application CSV export.

### Optional Gmail import

This is for **personal, local** development, separate from the public portable site. Download source and run Python 3.12 locally. No Gmail authorization is needed to test the sample queue.

1. In your own Google Cloud project, enable the Gmail API and create a Desktop OAuth client. If the consent screen is in testing, add your account as a test user. Some school/work Google accounts block this permission.
2. Save the downloaded Desktop client configuration as `credentials.json` in your private ApplicationOS config folder: `%LOCALAPPDATA%\ApplicationOS` on Windows, `~/Library/Application Support/ApplicationOS` on macOS, or `~/.config/ApplicationOS` on Linux (honors `XDG_CONFIG_HOME`). Create the folder if missing. Never share this file or the token.
3. Run `python -m app.gmail_auth` from the repository with the virtual environment active. Only approve if comfortable with Google’s Gmail read-only scope. The browser consent step is separate from starting the app.
4. Create a custom Gmail label (for example, `Recruiting`) and apply it only to messages you want reviewed. In **Mail review**, type the exact label name and choose a bounded date/quantity. Start the import yourself.

The adapter retrieves From and Subject plus internal date and label identifiers. It does not retrieve a body or attachment, so **it does not extract deadlines**. Only the inferred company, role, status, received date, source, review outcome, and a hashed message identifier enter the local queue. The label and date controls restrict the app’s requests: Google’s [restricted read-only Gmail permission](https://developers.google.com/workspace/gmail/api/auth/scopes) can technically read more than that label. This is not a verified public Gmail app. There is no background polling or sending. The previous broad sync was retired; if a former version already stored snippets, they are not automatically deleted or carried into the new queue.

## Privacy and scope

The FastAPI server is a single-user prototype without app authentication. **Run it on localhost and do not expose it to the public internet.** OAuth files and local databases are excluded from Git. Keep the service bound to `127.0.0.1`; do not expose or proxy it to other devices. Never commit your database, credentials, mailbox exports, or actual recruiting records. Use fictional records in public demos and screenshots.

## Roadmap

More reliable posting-ID duplicate detection, stronger suggestions and user-approved reminders, PostgreSQL integration testing and migrations, and authentication before any hosted deployment.

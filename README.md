# ApplicationOS v0.3.0
A local-first job application tracker for Project ACE. Manage application records, statuses, deadlines, next actions and notes. Filter records, inspect overdue actions, import/export CSV, view pipeline and weekly application counts, and move records on a Kanban board. Light/dark mode and responsive layout are included.

## CSV import
Use headers `company,role,status,url,applied,deadline,next_action,notes`; only company and role are required. Dates use YYYY-MM-DD. Duplicate company/role combinations are skipped (case and whitespace insensitive); different postings with the same company and role may require a distinct role label. Invalid rows are reported. Export and import locally; do not commit recruitment records.

## Upgrade from v0.1
Stop the server, back up applications.db, replace the source files, restart and run tests. The database schema is unchanged.

## Windows setup (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

## Tests
`python -m pytest -q` (inside the virtual environment).

## Architecture
Browser (HTML/CSS/JavaScript) â†’ FastAPI REST API â†’ SQLAlchemy â†’ SQLite. SQLite stores records in applications.db. PostgreSQL can be configured with DATABASE_URL (e.g. postgresql+psycopg://user:password@localhost/db), but has not yet been integration-tested. Dockerfile and CI workflow supplied; neither has been executed here.

## Scope and security
Single-user local prototype, without authentication. Do not expose it to the public internet. No Gmail connection, notifications, automatic submissions, or account creation are implemented. No real application records are bundled. CSV export covers all records. Database and credentials are excluded from Git.

## Roadmap
- React/TypeScript frontend and Tailwind styling
- PostgreSQL integration testing and schema migrations
- Gmail OAuth with read-only permissions and assessment extraction
- User-approved reminders and stronger posting-ID duplicate detection
- Authentication and secure deployment
## v0.3.0 - Recruitment Intelligence
ApplicationOS now integrates with Gmail to help users
manage recruitment communications alongside applications.
### New features
- Secure Google OAuth 2.0 authentication
- Read-only Gmail integration
- Recruitment email classification
- Employer identification
- Application matching suggestions
- Missing application detection
- Recruitment intelligence dashboard
- One-click Gmail synchronization
- Persistent SQLite email storage
- Duplicate email prevention
- Exponential backoff and API rate limiting
- Preliminary deadline extraction
- Eleven passing automated tests
### Gmail setup
1. Enable the Gmail API in Google Cloud Console.
2. Create a Desktop OAuth client.
3. Store credentials.json in a private local directory.
   On Windows, use %LOCALAPPDATA%\ApplicationOS.
4. Run python app/gmail_auth.py.
5. Authorize read-only Gmail access.
6. Launch ApplicationOS.
7. Navigate to /intelligence and select Sync Gmail.
### Security and limitations
OAuth credentials, tokens and local databases are excluded
from version control. Run the application on localhost.
Email classification and employer matching are heuristic.
Review suggested changes before updating applications.
Automatic background synchronization and deadline
notifications are planned for a future release.


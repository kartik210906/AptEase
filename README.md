# AptEase

React/Vite frontend and a local FastAPI + SQLite account service.

## Start the app

```powershell
npm install
npm run dev
```

This starts the frontend at `http://127.0.0.1:5173` and the account API at `http://127.0.0.1:8000`. Install backend dependencies once with `python -m pip install -r backend/requirements.txt`. The local SQLite database is created at `backend/data/aptease.sqlite3` on first API startup.

`Get started` opens Resident, Society Admin, and Super Admin login. Authentication is handled by FastAPI; protected routes verify the current session with the API. Residents can create accounts. Society Admin requests require an existing society ID and Super Admin approval. Super Admin accounts are created through the backend CLI, not public registration. The wider role portals remain previews until each portal stage is selected.

See [backend/README.md](backend/README.md) for API endpoints, migration commands, role setup, reset-token behavior, and tests.

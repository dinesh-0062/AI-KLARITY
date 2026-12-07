# AI-KLARITY

AI-KLARITY is an interview-preparation app in active development. The current checkout contains a React/Vite frontend and a FastAPI API with Firebase-backed authentication and resume upload/analysis. The analyzer supports a deterministic `AI_MODE=mock` for local development; mock feedback is generic and is not role-aware.

## Run locally

1. Install Docker Desktop and start Docker.
2. Run `docker compose up --build` from the repository root.
3. Open `http://localhost:5173` for the app or `http://localhost:8000/docs` for the API.

The compose file starts MongoDB for the planned migration, but this backend revision still uses SQLAlchemy; MongoDB is not yet connected. Authenticated UI flows require Firebase client settings and a backend Firebase service account. Health checks and mock analysis do not need an LLM key. See [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md) for current limits and [docs/RUNBOOK.md](docs/RUNBOOK.md) for operational notes.

## Development checks

- Backend syntax: from `backend`, run `venv/Scripts/python.exe -m compileall -q app` (PowerShell path: `venv\Scripts\python.exe`).
- Frontend: from `frontend/frontend`, run `npm run build` and `npm run lint` (or `npm.cmd` in PowerShell if script execution is restricted).

## Current feature coverage

Resume upload, parsing, analysis, history, and delete are available in the current implementation. Roadmaps, job market data, interviews/reports, voice, coding sandbox, full profile/auth lifecycle, MongoDB persistence and end-to-end journey tests remain incomplete. Do not treat sample dashboard figures as live candidate data.

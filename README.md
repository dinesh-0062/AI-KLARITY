# AI-KLARITY

AI-KLARITY is an interview-preparation app in active development. The current checkout contains a React/Vite frontend and FastAPI API with Firebase-backed authentication, SQLAlchemy persistence, resume analysis, job market insights, roadmaps, text and voice interviews, and an IT-only coding round. `AI_MODE=mock` runs without an LLM key; generated insights and interview/coding review are clearly labeled as estimates or heuristics.

## Run locally

1. Install Docker Desktop and start Docker.
2. Run `docker compose up --build` from the repository root.
3. Open `http://localhost:5173` for the app or `http://localhost:8000/docs` for the API.

Compose starts PostgreSQL and a separate network-disabled code runner. The current backend uses synchronous SQLAlchemy with psycopg; SQLite is used for local tests. Authenticated UI flows require Firebase client settings and a backend Firebase service account. Health checks, mock interview review, and mock resume analysis do not need an LLM key. See [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md) for current limits and [docs/RUNBOOK.md](docs/RUNBOOK.md) for operational notes.

## Development checks

- Backend syntax: from `backend`, run `venv/Scripts/python.exe -m compileall -q app` (PowerShell path: `venv\Scripts\python.exe`).
- Frontend: from `frontend/frontend`, run `npm run build` and `npm run lint` (or `npm.cmd` in PowerShell if script execution is restricted).

## Current feature coverage

Resume upload, parsing, target-role analysis and score history are available. Job market insights use a 24-hour cache and explicitly estimated sample data when no provider is configured. Guided onboarding builds a daily roadmap with a Today page, checklist, streak and missed-day rescheduling. Text and voice interviews support saved sessions and reports. Browser speech support varies; delivery scores are transcript/audio-derived estimates. The coding round includes a seeded question bank, Monaco editor, sample and hidden tests, SQL and system design prompts, and isolated execution for Python, JavaScript, Java, and C++. AI review is deterministic mock feedback. Real code execution requires Docker Compose; without the sandbox service, submissions fail closed.

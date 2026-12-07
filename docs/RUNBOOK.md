# Local runbook

## Start the application

1. Copy `backend/.env.example` to `backend/.env` only when local configuration is needed. `AI_MODE=mock` does not require an LLM key. Firebase authentication still requires Firebase client configuration for signed-in UI flows.
2. From the repository root, run `docker compose up --build`. Compose starts PostgreSQL, the API, the frontend, and the isolated coding runner.
3. Open `http://localhost:5173`, API docs at `http://localhost:8000/docs`, liveness at `/health`, and readiness at `/ready`.

The backend container applies Alembic migrations before serving. For direct backend work, use the virtual environment from `backend` and run `alembic upgrade head`. SQLite is used for automated tests; PostgreSQL is the Compose and production database.

## Checks

From `backend`, run `..\backend\venv\Scripts\python.exe -m unittest discover -s app\tests -v` (or activate `venv` first). From `frontend/frontend`, run `npm.cmd run lint` and `npm.cmd run build` in PowerShell when `npm.ps1` is blocked.

The API logs must not include request bodies, resume text, audio, authorization headers, or Firebase credentials. Keep user uploads out of the repository. A `X-Request-ID` response header is returned for support correlation; request IDs are not a substitute for tracing and are not currently written to structured logs.

## Health and degraded behavior

`/health` reports that the process responds. `/ready` checks the SQL database and returns HTTP 503 when it cannot query it. Coding execution fails closed with HTTP 503 when the isolated runner socket is unavailable. Mock analysis and sample job market data must remain labeled in the UI and must never be described as live market data.

## Operations still needed before production

- Configure trusted HTTPS termination, production CORS origins, Firebase credentials and secret management.
- Configure distributed rate limiting, request timeouts, centralized structured logs, metrics, alerting, and error tracking.
- Run the sandbox image and containment checks on a Docker capable host; this local environment did not provide Docker.
- Add scheduled database backups and verify restore procedures. Define user data export and account deletion workflows.
- Review dependency audit findings and pin/upgrade vulnerable dependencies before deployment.

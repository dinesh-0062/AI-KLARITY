# Local runbook

The compose stack is the intended local entry point. Copy `.env.example` to `backend/.env` only when configuring real credentials; mock mode and health checks do not need an LLM key. The current authenticated workflow still depends on Firebase configuration and the existing SQLAlchemy database setting, as recorded in `ASSUMPTIONS.md`.

```powershell
docker compose up --build
```

Then open `http://localhost:5173` and `http://localhost:8000/docs`. Use `/health` to check the API process. Do not expose the development stack publicly: it lacks production auth lifecycle, rate limits, and operational hardening.

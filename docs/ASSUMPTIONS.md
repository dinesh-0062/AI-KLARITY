# Assumptions and current implementation limits

- The repository is in a migration state. The current source of truth is `backend/app` and `frontend/frontend`; previously tracked app files are already deleted in the working tree and are intentionally left as-is.
- The delivered backend currently uses synchronous SQLAlchemy models, Alembic and Firebase ID-token authentication. The target is SQLAlchemy 2.0 async with Alembic, PostgreSQL in Docker/production and SQLite for tests. The async conversion and first-party JWT lifecycle are not complete.
- `AI_MODE=mock` is the no-key local default. Resume scores use deterministic heuristics and a small built-in skill map; they are estimates, not a substitute for a human review or a comprehensive role taxonomy.
- PostgreSQL replaces the previous document-database plan and is included in the local compose stack. Existing SQLAlchemy tables and Alembic revisions are retained; future upgrades must preserve existing tables and data.
- The current Alembic history includes `users`, `resumes`, `resume_analyses`, market snapshots and details, and roadmap tables. Remaining interview, voice, coding, report, audit and job tables are future phases.
- Firebase sign-in still requires frontend Firebase configuration and a backend service account for authenticated routes. Health endpoints and the frontend build do not require either.
- Job market values, resume scoring and other generated insights must be clearly labeled sample/estimated until connected to verified providers.
- Roadmap generation and onboarding are deterministic. The first-run wizard ends at the roadmap; the baseline interview handoff belongs to the later interview phase. Voice, interview reports, coding sandbox, account export/deletion, and analytics remain incomplete.

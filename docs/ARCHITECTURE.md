# Architecture

## Current implementation

The browser app is a React/Vite single-page application under `frontend/frontend`. It uses React Router and Firebase client authentication. The FastAPI app under `backend/app` exposes versioned auth synchronization, profile, resume, market, roadmap, interview, and coding endpoints. Text and voice interviews use built-in questions and deterministic mock scoring. Voice clips are transient unless a user explicitly consents to retention. Coding problems and test cases are seeded relationally; candidate programs run in a separate network-disabled sandbox service.

Persistence uses the existing SQLAlchemy ORM models and Alembic migration history. The current request handlers and database session are synchronous. PostgreSQL is the Docker/production target; SQLite is the local test target. The planned API architecture uses SQLAlchemy 2.0 async sessions, with an additive Alembic migration path that preserves existing tables and data. The async conversion is not part of this planning update.

## Relational data model

The target tables are `users`, `refresh_tokens`, `resumes`, `resume_analyses`, `market_snapshots`, `market_skill_demands`, `market_locations`, `market_companies`, `roadmaps`, `roadmap_days`, `interview_sessions`, `interview_turns`, `voice_metrics`, `coding_problems`, `coding_problem_languages`, `coding_test_cases`, `coding_submissions`, `coding_submission_results`, `reports`, `audit_logs`, and `jobs`. The Phase 2 migration adds resume score fields and market snapshot/detail tables; Phase 3 adds onboarding profile fields and roadmap tables. Later phase migrations add interview, voice, and coding tables without dropping existing tables.

Ownership and parent-child relationships use foreign keys: user-owned records reference `users.id`; resume analyses reference `resumes.id`; roadmap days reference `roadmaps.id`; interview turns reference `interview_sessions.id`; voice metrics reference `interview_turns.id`; coding submissions reference users and problems; reports reference users and optionally sessions. Use cascading deletes only where the privacy deletion policy requires them. `users.email` is unique. Add `(user_id, created_at)` indexes on user-owned tables queried by owner and recency, plus indexes for foreign-key and cache lookup columns. Store validated AI output in JSON columns; keep ordinary business fields relational and queryable.

Coding submissions and their per-test results use `coding_submissions` and `coding_submission_results`; problem definitions and test cases use `coding_problems` and `coding_test_cases`. Hidden test inputs and outputs are not included in API responses. Submission history is owner-scoped. Coding access is determined from the user's target role, and the UI hides the round for non-IT roles.

Refresh tokens, temporary uploads and cached market snapshots use indexed expiry timestamps and scheduled cleanup. Alembic upgrades must preserve existing tables and data; do not add a migration that drops or recreates an existing table to change its schema.

## Data boundaries

Resume contents and candidate answers are untrusted user data. Treat them as quoted input to model prompts, validate model responses against Pydantic schemas, and never use model output as authorization or an executable command. The current analyzer limits prompt input to 12,000 characters. Uploads are parsed in memory and are not saved as files by the current resume route.

The coding runner is built as a separate container with no network, database, or host filesystem mount. The API reaches it through a private Unix socket volume. Each execution runs under a per-job unprivileged UID with CPU, address-space, process-count, file-size, wall-clock, and output limits. The runner container has a read-only root filesystem and an ephemeral `/tmp`; only its socket and temporary execution files are writable. Docker is required to run real submissions. Without the runner, the API returns 503 and does not execute code in the backend process.

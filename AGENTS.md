# Repository guidance

- Treat `.env`, Firebase service-account JSON, resumes and audio as private data. Never print their contents, commit them, or add them to logs.
- Preserve unrelated working-tree changes. This checkout contains an in-progress migration with pre-existing deletions.
- Backend source is under `backend/app`; frontend source is under `frontend/frontend/src`.
- Run Python commands from `backend` using its virtual environment. Run npm commands from `frontend/frontend` using `npm.cmd` in PowerShell environments where `npm.ps1` is blocked.
- Keep mock and sample insights visibly labeled. Do not invent market statistics, job links, candidate experience, or AI capabilities.
- Current auth and persistence are Firebase + synchronous SQLAlchemy. Do not claim MongoDB or first-party JWT auth until those are actually migrated.

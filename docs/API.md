# API (current)

- `GET /health`: process health and active AI mode.
- `GET /ready`: API readiness only; database readiness is not checked yet.
- `POST /api/v1/auth/sync`, `GET /api/v1/auth/me`: Firebase-backed user synchronization/profile.
- `POST /api/v1/resumes`: authenticated PDF/DOCX upload, target-role analysis and version creation (5 MB cap). Send multipart fields `target_role` and `file`.
- `GET /api/v1/resumes`: list current user's resume records.
- `GET /api/v1/resumes/{id}/analysis`: read an owned analysis, parsed sections, sub-scores, rewrites and score change.
- `DELETE /api/v1/resumes/{id}`: delete an owned resume and associated analysis.
- `GET /api/v1/market?role={role}&region={region}`: authenticated role-market summary. Results are cached for 24 hours. The no-key provider returns explicitly estimated sample data; its source timestamp is shown, and company names are omitted when no source supplies them.
- `PUT /api/v1/profile`: save onboarding profile fields and completion state.
- `POST /api/v1/roadmaps`: create an owner-scoped day-by-day plan using resume gaps and market-demand topics.
- `GET /api/v1/roadmaps`: list the current user's plans.
- `GET /api/v1/roadmaps/{id}`: read an owned roadmap and checklist.
- `GET /api/v1/roadmaps/today`: read the next action; overdue unchecked days are automatically rescheduled.
- `PATCH /api/v1/roadmaps/{id}/days/{day_number}`: update a day checklist item.
- `POST /api/v1/roadmaps/{id}/rebalance`: explicitly reschedule missed days.

Interactive API schema is available at `/docs` while the backend is running. Interview, voice, coding and account lifecycle endpoints remain TODO.

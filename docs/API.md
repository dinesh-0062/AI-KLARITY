# API (current)

- `GET /health`: process health and active AI mode.
- `GET /ready`: API readiness only; database readiness is not checked yet.
- `POST /api/v1/auth/sync`, `GET /api/v1/auth/me`: Firebase-backed user synchronization/profile.
- `POST /api/v1/resumes`: authenticated PDF/DOCX upload and analysis (5 MB default cap).
- `GET /api/v1/resumes`: list current user's resume records.
- `GET /api/v1/resumes/{id}/analysis`: read an owned resume analysis.
- `DELETE /api/v1/resumes/{id}`: delete an owned resume and associated analysis.

Interactive API schema is available at `/docs` while the backend is running. Roadmap, market, interview, voice, coding and account lifecycle endpoints remain TODO.

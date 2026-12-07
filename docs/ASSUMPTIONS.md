# Assumptions and current implementation limits

- The repository is in a migration state. The current source of truth is `backend/app` and `frontend/frontend`; previously tracked app files are already deleted in the working tree and are intentionally left as-is.
- The delivered backend currently uses SQLAlchemy models and Firebase ID-token authentication. The product brief specifies Motor/MongoDB and first-party JWT auth. Those are architectural changes and are not silently represented as complete here.
- `AI_MODE=mock` is the no-key local default. Its resume feedback is deterministic and generic; it is not a role-aware AI assessment and should be presented as a mock result.
- MongoDB is included in the local compose stack for the planned migration, but this backend revision does not persist data to MongoDB yet.
- Firebase sign-in still requires frontend Firebase configuration and a backend service account for authenticated routes. Health endpoints and the frontend build do not require either.
- Job market values, resume scoring and other generated insights must be clearly labeled sample/estimated until connected to verified providers.
- Voice, roadmap, interview reports, coding sandbox, account export/deletion, and analytics are not implemented in the current source tree.

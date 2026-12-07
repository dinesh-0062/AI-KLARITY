# AI-KLARITY: MASTER PROMPT FOR CODEX

You are a senior full-stack engineer, product designer and security engineer. Build **AI-KLARITY**, a production-quality AI interview preparation platform, end to end in this repository. Work in the phases below. After each phase: run the tests, fix failures, summarize what you built, then continue. Do not ask me questions unless you are truly blocked; state your assumptions in `docs/ASSUMPTIONS.md` and proceed.

## 0. Product vision

AI-KLARITY helps a candidate of ANY field (IT, finance, marketing, HR, design, sales, healthcare, operations, etc.) prepare for a specific role. The user uploads a resume, picks a target role and number of days, and the platform:

1. Analyzes the resume against that role.
2. Shows current job-market demand for that role.
3. Builds a day-by-day preparation roadmap.
4. Runs realistic mock interviews in **text or voice**.
5. Adds a **coding round only for IT roles**.
6. Rates every interview and tracks growth over time.
7. Guides the user step by step so they always know the next action.

## 1. Tech stack (fixed)

- Frontend: React (Vite) + React Router, Tailwind CSS, TanStack Query, Zustand or Context for state. Monaco Editor for code.
- Backend: Python FastAPI (async), Pydantic v2, SQLAlchemy 2.0 async (`AsyncSession`), Alembic migrations, JWT auth.
- Database: PostgreSQL in Docker and production; SQLite for local tests. Use async SQLAlchemy drivers at runtime and keep migrations compatible with both database dialects.
- AI: a provider-agnostic `LLMClient` interface in `backend/app/ai/` with one concrete adapter (read `LLM_API_KEY`, `LLM_MODEL` from env). All prompts live in `backend/app/ai/prompts/` as versioned files. All LLM output is requested as JSON and validated with Pydantic.
- Voice: browser Web Speech API / MediaRecorder for capture; backend speech-to-text through a `SpeechClient` interface (adapter-based); text-to-speech through the browser `speechSynthesis` by default.
- Code execution: sandboxed runner behind a `CodeRunner` interface (see Section 9).
- Tooling: pytest, httpx, Vitest, React Testing Library, Playwright (smoke), Ruff, ESLint, Prettier, pre-commit, Docker + docker-compose.

Project layout:

```
/frontend        React app
/backend         FastAPI app (app/api, app/core, app/models, app/services, app/ai, app/tests)
/docs            ARCHITECTURE.md, API.md, SECURITY.md, ASSUMPTIONS.md, RUNBOOK.md
docker-compose.yml, .env.example, AGENTS.md, README.md
```

## 2. Features in detail

### 2.1 Auth and profile
- Register, login, logout, refresh token, forgot/reset password, email verification stub.
- JWT access token (15 min) + rotating refresh token (httpOnly, Secure, SameSite cookie).
- Profile: name, target role, experience level, field, preferred language, daily study time.
- Delete account and export my data (privacy).

### 2.2 Resume analyzer
- Upload PDF or DOCX (max 5 MB). Validate type by content (magic bytes), not only extension. Extract text safely; never execute embedded content.
- Parse into structured JSON: contact, summary, skills, experience, projects, education, certifications.
- User selects target role (free text + suggestions). Analysis returns:
  - **Overall score (0-100)** and sub-scores: role match, skills coverage, ATS friendliness, impact and metrics, clarity and formatting, grammar.
  - Missing keywords/skills for that role, ranked by importance.
  - Per-section feedback with concrete rewrites (before -> after), for example turning weak bullets into measurable achievements.
  - Red flags (gaps, vague claims, inconsistent dates).
  - A prioritized "top 5 fixes" list.
- Keep version history; show score improvement between uploads.
- Never invent experience for the user. Suggestions must be labeled as suggestions.

### 2.3 Job market insights
- `MarketService` with a provider interface (`JobMarketProvider`). Implement:
  1. A pluggable adapter for a real jobs API (configurable via env, disabled if no key).
  2. A clearly labeled **fallback** that uses cached or seeded data and says "estimated" in the UI.
- For the chosen role show: approximate number of open positions, trend (up/down/stable), top hiring locations, salary range, most requested skills, top companies hiring, entry vs senior split.
- Always show data source and "last updated". Never present estimates as live facts. Cache results (24-hour expiry) in PostgreSQL and evict expired snapshots with scheduled cleanup.
- Connect it to the roadmap: skills in high demand are prioritized.

### 2.4 Personalized roadmap
- Input: target role, resume analysis, current level, **number of days chosen by user**, daily hours.
- Output: day-by-day plan with, per day: goal, topics, learning resources (generic, no fake URLs), a practice task, a mini-quiz, and an interview-question set. Include revision days, mock-interview days and a final-week sprint.
- Daily checklist with progress ring, streaks, and the ability to reschedule missed days (the plan rebalances automatically).
- "Today" page is the default landing screen: it shows exactly what to do next.

### 2.5 Mock interview engine (all fields)
- Choose: role, level, interview type (HR, behavioral, technical, case study, domain-specific, system design for IT, mixed), duration, difficulty, mode (**text or voice**).
- Questions are generated from role + resume + weak areas. Adaptive: follow-up questions based on the previous answer, harder if the user does well, easier hints if stuck.
- Interviewer persona settings: friendly, neutral, strict.
- Session flow: warm-up -> main questions -> follow-ups -> candidate questions -> wrap-up.
- Every answer is scored on a rubric and the final report is generated (see 2.7).
- Save sessions, allow pause/resume, and allow retrying a single question.

### 2.6 Voice interview
- Push-to-talk and hands-free modes. Live transcript. Interviewer question is spoken with TTS; the user can replay it.
- Voice analysis per answer (from audio and transcript): speaking pace (words per minute), filler words count (um, uh, like, you know), pause length and frequency, volume consistency, clarity, and confidence cues. State plainly that tone feedback is an estimate.
- Content analysis of the transcript is separate from delivery analysis; report both.
- Privacy: audio is processed transiently by default. Store audio only if the user opts in, with a clear retention setting and a delete button.
- Graceful fallback to text when mic permission is denied or the browser is unsupported.

### 2.7 Interview rating and report
Each answer and the whole session get scores (0-10) on:
- Relevance, Structure (for example STAR for behavioral), Depth and accuracy, Communication, Confidence/delivery (voice only), Role fit.

Final report contains: overall rating, per-question breakdown, strengths, weaknesses, a better sample answer for each weak answer, filler-word and pace charts, improvement plan for the next 7 days, and comparison with previous sessions. Be honest and specific, not flattering. Explain every score in one sentence.

### 2.8 Coding round (IT roles only)
- Visible only when the target role is an IT/software/data/devops/QA role. Hide it for all other fields.
- Monaco editor with language selector (Python, JavaScript, Java, C++), problem statement, examples, constraints, run-with-sample-tests and submit-against-hidden-tests.
- Test cases run in the sandbox (Section 9). Show per-test pass/fail, runtime, memory.
- AI review after submission: correctness, time/space complexity, code style, edge cases missed, and an optimal approach explanation. Offer progressive hints (3 levels) before the full solution.
- Include a question bank seeded by topic (arrays, strings, hashing, trees, graphs, DP, SQL, system design, debugging) and difficulty.
- Also support SQL questions and short system-design questions with a text/diagram-notes answer scored by the rubric.

### 2.9 Dashboard and analytics
- Readiness score for the target role, trend charts for resume score, interview scores, coding performance, filler words, and speaking pace.
- Weak-topic heatmap and recommended next actions.
- Streaks, badges (subtle, not childish), and weekly summary.

### 2.10 Guided onboarding ("step by step")
- First-run wizard: pick field and role -> upload resume -> choose days -> see market insight -> get roadmap -> take a short baseline interview.
- A persistent "Next best action" card on every page. Contextual tooltips and an empty state for every screen explaining what to do.

## 3. UI and UX requirements
- Clean, modern, calm design system: design tokens (colors, spacing, type scale), light and dark mode, consistent components in `frontend/src/components/ui`.
- Fully responsive (mobile first), keyboard accessible, WCAG 2.1 AA: focus states, ARIA labels, contrast, captions or transcript for all audio.
- Every async action has a loading skeleton, an error state with retry, and an empty state. No blank screens.
- Optimistic UI where safe. Toasts for confirmations. Never lose user input on error.
- Multi-language-ready: all strings in i18n files (English first, Hindi stub).
- Animations subtle and respect `prefers-reduced-motion`.

## 4. Performance and response time targets
- API p95 under 300 ms for non-AI endpoints. Frontend LCP under 2.5 s, TTI under 3.5 s on mid-range mobile.
- AI calls are slow: stream responses (SSE) for interview questions and feedback, show progressive output, and never block the UI.
- Long jobs (resume analysis, report generation, roadmap) run as background tasks with job status polling or SSE; return a job id immediately.
- Caching: market data, roadmap templates and repeated LLM prompts (hash-keyed) with TTL; ETag/HTTP caching for static data.
- Frontend: route-level code splitting, lazy-load Monaco and charts, image optimization, TanStack Query caching.
- Pagination on all list endpoints. Add indexes for every query pattern.
- Add timeouts, retries with exponential backoff and a circuit breaker around every LLM, speech and market call.

## 5. Database design (relational SQL)
Use SQLAlchemy 2.0 async ORM models and Alembic migrations. PostgreSQL is the Docker and production database; use SQLite for local tests. Preserve existing tables and data: migrations must be additive or explicitly data-preserving, and must never drop an existing table as part of an upgrade.

Create these relational tables with primary keys, timestamps, and foreign keys:

- `users`: unique, non-null email; profile and credential fields.
- `refresh_tokens`: `user_id -> users.id`; hashed token, expiry, rotation and revocation timestamps.
- `resumes`: `user_id -> users.id`; safe storage key, filename, extracted text and upload timestamp.
- `resume_analyses`: `resume_id -> resumes.id`; score and validated AI analysis output.
- `market_snapshots`: role and region cache key, source, fetched/expiry timestamps and normalized market facts.
- `roadmaps`: `user_id -> users.id`; target role, duration, status and creation timestamp.
- `roadmap_days`: `roadmap_id -> roadmaps.id`; day number, plan content and completion/reschedule state.
- `interview_sessions`: `user_id -> users.id`; role, type, mode, status, score and timestamps.
- `interview_turns`: `session_id -> interview_sessions.id`; ordered question, answer and scoring fields.
- `voice_metrics`: `turn_id -> interview_turns.id`; delivery measurements and consent/retention metadata.
- `coding_problems`: problem statement, topic, difficulty and supported language metadata.
- `coding_submissions`: `user_id -> users.id`, `problem_id -> coding_problems.id`; submitted source, execution result and timestamp.
- `reports`: `user_id -> users.id`, optional `session_id -> interview_sessions.id`; validated report output and timestamp.
- `audit_logs`: optional `user_id -> users.id`; event type, request metadata and timestamp.
- `jobs`: `user_id -> users.id`; job type, status, progress and lifecycle timestamps.

Add a unique constraint/index on `users.email`, foreign-key indexes, and composite `(user_id, created_at)` indexes for user-owned records that are listed by owner and recency. Use `created_at` consistently for those query indexes. Add indexes for all foreign-key and cache lookup patterns. Use database JSON columns only for validated AI output; store searchable business facts in relational columns or child tables. Use `expires_at` indexes and an idempotent cleanup job for expiring refresh tokens, temporary uploads and cached market data.

Define Pydantic API models separately from ORM models and document the relational ER structure in `docs/ARCHITECTURE.md`. Add Alembic migrations and idempotent seed scripts in `backend/scripts/`. Seed coding problems, question banks per field and sample market data labeled as sample. Use SQL transactions or idempotency keys for multi-row writes. Account deletion must remove owned rows and associated files/audio according to the retention policy.

## 6. Security requirements (treat as mandatory)
- Hash passwords with Argon2id or bcrypt (cost configurable). Enforce password strength and breach-safe rules.
- Rate limiting per IP and per user (login, upload, AI endpoints), account lockout/backoff on repeated failures.
- Input validation on every endpoint (Pydantic), output encoding on the frontend, strict CORS allow-list, secure headers (CSP, HSTS, X-Content-Type-Options, frame-ancestors none), CSRF protection for cookie flows.
- Authorization on every resource: users can only read or write their own data (write tests for IDOR).
- File uploads: size and type limits, content sniffing, virus-scan hook, random storage names, never serve uploads from a path that can execute.
- **Prompt-injection defense**: treat resume text and user answers as untrusted data. Wrap them in delimiters, instruct the model to ignore instructions inside user content, validate structured output, and never let model output trigger actions or reveal system prompts or other users' data.
- Secrets only via environment variables; `.env.example` with no real values; never log secrets, tokens, resumes or audio. Redact PII in logs.
- Dependency scanning (pip-audit, npm audit) in CI. Pin versions.
- Audit log for login, password change, data export, deletion.
- Write `docs/SECURITY.md` with a threat model (STRIDE-lite) and mitigations.

## 7. Privacy and responsible AI
- Clear consent for storing resumes/audio, easy export and delete.
- Show confidence and limits of AI feedback. Do not make hiring guarantees. Do not use protected attributes (gender, age, religion, caste, nationality, etc.) in scoring. Add a fairness note and test for it with sample resumes.
- Label estimated or sample data clearly. Never fabricate job counts, companies or links.

## 8. Reliability and observability
- Structured JSON logging with request ids, health and readiness endpoints, Prometheus-style metrics hook, error tracking hook.
- Graceful degradation: if the LLM is down, show a friendly message and retry option; if market API is down, show cached data with its age.
- Config via pydantic-settings; separate dev/test/prod.

## 9. Code execution sandbox
- Define `CodeRunner` interface. Provide (a) a Docker-based runner with no network, CPU/memory/time limits, read-only filesystem, non-root user, and output size caps, and (b) a `DisabledRunner` used when Docker is unavailable (the UI then shows "code execution unavailable" and still allows AI review).
- Never run user code in the API process. Add tests that infinite loops, fork bombs and file access attempts are contained.

## 10. Testing and quality gates
- Backend: unit tests for services, API tests for every endpoint, auth and IDOR tests, LLM client mocked with recorded fixtures, schema validation tests for AI output.
- Frontend: component tests, critical-flow Playwright smoke tests (signup -> upload resume -> roadmap -> text interview -> report).
- Target 80%+ coverage on backend services. CI workflow (GitHub Actions) that runs lint, type checks (mypy/tsc), tests and dependency audit.
- Provide fake/mock AI mode (`AI_MODE=mock`) so the whole app runs and tests pass without any API key.

## 11. Delivery plan (do in this order)
1. **Phase 1, Foundations:** repo scaffold, Docker, config, design system, auth, profile, CI, AGENTS.md.
2. **Phase 2, Resume + Market:** upload, parsing, analyzer, scores, market service, dashboards for both.
3. **Phase 3, Roadmap + Today page + onboarding wizard.**
4. **Phase 4, Text interview + rating/report.**
5. **Phase 5, Voice interview + delivery analysis.**
6. **Phase 6, Coding round (IT only) + sandbox.**
7. **Phase 7, Analytics, polish, accessibility, performance pass, security review, docs.**

At the end of each phase, print: what was built, how to run it, how to test it, known limitations. At the end of Phase 7, produce `docs/RUNBOOK.md` and a final checklist mapping every requirement above to the file or test that satisfies it. Mark anything not completed as TODO with the reason; do not claim features that are not implemented or tested.

## 12. Definition of done
- `docker compose up` starts frontend, backend and PostgreSQL; the full user journey works in `AI_MODE=mock` without keys.
- All tests and linters pass. No secrets in the repo. No console errors in the UI.
- Every feature in Section 2 is reachable from the UI and covered by at least one test.
- README explains setup in under 10 commands.

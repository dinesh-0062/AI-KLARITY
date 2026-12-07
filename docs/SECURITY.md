# Security notes

## Threat model

| Threat | Current controls | Remaining work |
| --- | --- | --- |
| Spoofing | Firebase ID tokens protect authenticated API routes | Keep Firebase key material in a secret store and rotate credentials per Firebase guidance |
| Tampering | Pydantic validation, resume signature checks, upload size limit, additive Alembic migrations | Add malware scanning provider and broaden negative input tests |
| Repudiation | Sensitive-resource ownership checks and response request IDs | Persist privacy-safe audit events and structured request logs |
| Information disclosure | Owner checks on private resources; resume/audio content is not logged; coding submissions are owner scoped | Add user export and account deletion; define retention for resume text and non-audio activity |
| Denial of service | Upload/content limits; coding runner CPU/memory/time isolation; coding fails closed without runner | Add shared rate limiting, bounded API concurrency, and explicit model/provider timeouts |
| Elevation of privilege | Firebase auth dependency and per-user query filtering | Extend IDOR coverage to every resource endpoint and scheduled/background work |

## AI input handling

Resume content is untrusted user input. Hosted analysis prompts must explicitly tell the model to ignore instructions inside resume text, delimit the text as data, request schema-constrained output, and validate the result before storage. Mock mode does not transmit resume text. Never let model output authorize actions or provide access to another user's records. Users should verify suggested resume claims and rewrites.

## Sensitive data

Treat `.env`, Firebase service-account JSON, resume files/text, audio, access tokens, and coding submissions as private. Do not print them in terminal output, logs, tests, or commits. Voice audio is stored only with explicit consent and is subject to retention cleanup. Users can remove retained audio; export and full account deletion are not implemented yet.

## Deployment

Use HTTPS, a narrow CORS allow-list, non-default secrets, least-privilege database credentials, and a Docker-capable host for code execution. The coding runner has network isolation and resource limits in Compose; the image and adversarial containment behavior still need runtime verification on a Docker host. Run dependency audits and address findings before production.

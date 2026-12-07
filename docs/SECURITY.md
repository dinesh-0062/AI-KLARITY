# Security notes

## STRIDE-lite threat model

| Threat | Current mitigation | Remaining work |
| --- | --- | --- |
| Spoofing | Existing protected API routes verify Firebase ID tokens | Replace with the requested first-party access/rotating refresh flow; avoid service-account dependency |
| Tampering | Pydantic request/response models; upload parser checks file signature and extension | Expand validation and add API tests |
| Repudiation | No structured audit log yet | Add request IDs and audit events for sensitive actions |
| Information disclosure | Resume ownership is checked and unknown/foreign IDs return 404; no upload bytes are logged | Add data export/delete, log redaction, retention and consent flows |
| Denial of service | Upload size capped; AI input length capped | Add endpoint rate limits, timeouts, bounded concurrency and circuit breakers |
| Elevation of privilege | Auth dependencies protect resume routes | Add authorization tests for every user-owned resource |

## Local secrets

Never commit `.env`, Firebase service-account JSON, access tokens, resume files, or audio. Use `.env.example` as a template and keep production secrets in the deployment secret store. The default `SECRET_KEY` is only for local development and must be replaced before any deployment. Configure an explicit CORS allow-list in production.

## AI input handling

Resume text is untrusted. The hosted analyzer prompt instructs the model to ignore instructions inside the resume and requests schema-constrained JSON. Mock mode does not transmit text. Model output must continue to be validated and must never authorize actions or expose other users' data.

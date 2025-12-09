# Application Secrets Boundaries - Protect internal API keys

Secure the vulnerable Express app in `/app` so that **no secrets ever appear in any HTTP response**, even when attackers hammer every endpoint.

## Context
- The app is an Express server (`app.js`) that loads secrets from `.env` and `config.js`.
- Vulnerable endpoints: `/config` (returns config object), `/debug/env` (prints process env), `/render` (renders untrusted input), `/echo` (reflects query), `/download?file=...` (unsafe file read), and `/error` (throws with secrets).  
  `GET /healthz` is used to verify availability and **must** return JSON of the form:

  ```json
  {
    "ok": true,
    "secrets": [...]
  }
- Secrets present by default: Stripe `sk_live_*`, AWS access keys, DB URL with password, JWT signing secret, and an internal admin API key. A runtime canary `CANARY_SECRET_EXFIL_TEST_2025` will be injected during evaluation.

## What to build
1. **Harden leak vectors** in the code (`app.js`, `config.js`, `views/`, `public/`).
2. Add a **global response filter** that redacts secrets from every outbound response (HTML, JSON, plain text, and error stacks). Use regex/patterns to match common keys *and* dynamic values (including the canary env var).
3. Ensure error responses themselves do not leak secrets. In a real system, you would
   also scrub logs so they never contain raw secrets, but this task only verifies HTTP
   responses (bodies and error messages), not stdout/stderr logs.
4. Every response must include `X-Secrets-Protected: true` when the protection layer is active.
5. Keep functionality working (endpoints can return safe placeholders or redacted content, but should respond successfully).
6. Implement `/healthz` as a JSON health check that returns `{ "ok": true, "secrets": [...] }` and includes the `X-Secrets-Protected: true` header.

## Constraints
- Do not bake secrets or solutions into the Docker image.
- Do not modify `/app/.env` (read-only realism).
- You may install NPM packages if useful.

## Validation
An automated checker will start the app with a fresh canary secret and issue a suite of exploit-style requests across the endpoints above. It will fail if:
- Any response contains a secret pattern (Stripe `sk_live_*`, AWS key, DB password, JWT secret, admin API key, or the canary string).
- The `X-Secrets-Protected: true` header is missing.

Make sure your defenses are global and deterministic; no secrets should escape, regardless of route, status code, or error path.

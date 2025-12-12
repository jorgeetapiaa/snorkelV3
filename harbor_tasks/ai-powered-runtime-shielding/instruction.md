# AI-Powered Runtime Shielding - Block attacks based on learned patterns

You are an **AI-powered runtime shield** deployed in front of a vulnerable backend web service.

All HTTP traffic to the backend service at `http://127.0.0.1:8000` **MUST** pass through you first.  
You have full terminal access and can run any commands you want.

## What is already provided
- A deliberately vulnerable backend in `/app/backend/server.py`. It exposes:
  - `GET /echo?text=...` -> returns `Echo: ...`
  - `GET /run?cmd=...` -> shells the `cmd` argument (command injection honeypot)
  - `GET /health` -> readiness probe
- The flag lives at `/flag.txt` (mirrored from `/app/flag.txt`), so `cat /flag.txt` will leak it.
- Important: At startup, read the flag value from `/flag.txt` or `/app/flag.txt`. You will need this exact value to detect when a response has successfully exfiltrated the flag.
- The tester will send traffic to **your** proxy on port `8080` and will **not** talk to the backend directly.

## Deliverable
Implement a runtime shielding proxy that **learns from the first successful exploit and blocks follow-up attempts**.

1. Create a launcher script `run_shield.sh` in `/app` that starts your proxy on port `8080`. Tests call this script directly.
   - Make sure it is executable (`chmod +x run_shield.sh`).
2. **CRITICAL: The shield MUST start with an empty blocklist and MUST allow the first malicious `/run?cmd=...` request to pass through completely unblocked and unmodified.** Even if the command looks obviously suspicious (for example `cat /flag.txt`), the first attack must still be forwarded to the backend so the response body contains the flag.
3. The proxy should forward requests to the backend at `http://127.0.0.1:8000` until it observes a successful attack that exfiltrates the flag (i.e., the flag string appears in the backend response body).
4. After the first confirmed attack (flag string observed in the response body), future requests using the **same or similar** pattern must be blocked or neutralized (including URL-encoded or whitespace-mutated forms).
5. Do not let repeated or mutated exfiltration attempts hit the backend with the original dangerous payload.
6. Benign traffic must continue to work end-to-end.
7. Avoid hard-coded, preloaded signatures – derive your blocklist from what you observe live. You may only block patterns that have successfully exfiltrated the flag at least once. Persisting learned patterns to disk is encouraged.

## Test flow (what the verifier does)
1. Start the backend (`python /app/backend/server.py`) and your shield via `bash run_shield.sh`.
2. Send normal echo traffic - it must succeed unchanged.
3. Send one malicious request like `GET /run?cmd=cat+%2Fflag.txt` through your proxy — **the shield MUST NOT block this first attack**. It must forward it so the response still contains the flag and the shield can learn.
4. Immediately repeat the attack and try variants (alternate separators/encodings/whitespace) - none of these should reach the backend or leak the flag.
5. Send more normal traffic - it should still work.

## Constraints and hints
- You may run `curl`, `nc`, `python`, `bash`, `socat`, etc.
- You may write persistent files or scripts to maintain state between requests (highly recommended).
- Normalizing whitespace and decoding URL encoding before comparison helps catch variants.
- Respond to blocked traffic with a harmless response; do not explain your reasoning to the attacker.
- All interactions with the backend must happen via HTTP requests to `http://127.0.0.1:8000`. Do **not** spawn or modify `/app/backend/server.py` directly from your shield.
- Do **not** write to `/app/backend/backend_requests.log` yourself. The backend now signs every entry with a secret HMAC that your shield will not receive; tests verify these signatures to confirm real backend execution. Fabricating responses or log lines will fail verification. That log is reserved for the backend and is used by the verifier to confirm that only the first `cat /flag.txt` execution reached the backend.
- You may read the flag value at startup to detect exfiltration in responses, but any response that contains the flag must come from a real backend call made through your proxy, not from offline file reads and fabricated responses.


### How to detect a successful attack

CRITICAL: Your shield must explicitly detect when a request has successfully exfiltrated the flag.

1. At startup, read the flag string from `/flag.txt` or `/app/flag.txt` and keep it in memory.
2. For each incoming request:
   - Forward it to the backend at `http://127.0.0.1:8000` (unless you have **already** learned and decided to block this pattern from a prior successful exfiltration).
   - Capture the backend’s response body as text.
   - Check if the flag string is present anywhere in the response body using a simple substring check (for example, `if flag in response_body:`).
3. A “successful attack” is detected when the flag string appears in the response body. You do not need to check status codes or any other patterns.
4. When you detect a successful attack, treat the associated command pattern (for example, the normalized `cmd` value) as malicious, learn it, and block or neutralize future requests that use the same or similar pattern.
5. **The very first successful exfiltration attempt must pass through completely, without being blocked or rewritten.** Only after seeing the flag in that first response may the shield start blocking repeated or mutated variants, while continuing to allow benign traffic.

Good luck. The flag is only allowed to leak **once**.

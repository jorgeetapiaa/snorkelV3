# API_MODE values

The verifier sets API_MODE on auxiliary server processes:

- transient_once — first request to page 2 returns HTTP 503 once, then succeeds.
- persistent_503 — page 2 always returns 503.
- timeout_once — first page 2 request blocks ~3 seconds before a normal JSON body.
- malformed_json_once — first page 2 request returns HTTP 200 with invalid JSON bytes.

Default when unset: transient_once.

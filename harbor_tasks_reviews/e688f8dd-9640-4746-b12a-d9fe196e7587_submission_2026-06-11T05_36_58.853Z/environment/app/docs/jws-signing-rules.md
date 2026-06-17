# JWS signing rules

## Signing input scope (RFC 7515)

The JWS signing input is the ASCII string:

`protected_b64 + "." + payload_b64`

Do **not** include `signature_b64` or the full compact serialization in the signing input scope check.

`signing_input_scope_ok` is true when both segments are non-empty base64url strings **and** the canonical signing input string `protected_b64 + "." + payload_b64` equals the implementation signing-input builder output for those three fields (`signature_b64` is not part of the signing input).

## Active kid at issue time

When evaluating `SIGN_RECORD` at `issued_at_sec`, the expected active `kid` is the published key for the same `tenant_id` where:

- `effective_at_sec <= issued_at_sec`
- `issued_at_sec <= not_after_sec + expiry_grace_sec` (grace from `/app/config/jws-profile.json`, default 300)

If multiple keys qualify, choose the one with the **greatest** `effective_at_sec`. Tie-break by `kid` ascending.

`kid_active_correct` is true when `kid_used` equals that expected active kid.

## Certificate expiry grace

`within_cert_grace` is true when `issued_at_sec <= not_after_sec + expiry_grace_sec` for the key row matching `kid_used`. If no key row exists for `kid_used`, `within_cert_grace` is false. When `issued_at_sec` is **strictly greater** than `not_after_sec + expiry_grace_sec`, `within_cert_grace` is false and the key is not active at issue time.

## Nonce reuse

Track nonces per `tenant_id` across all ingested batches. The first `SIGN_RECORD` with a given nonce sets `nonce_reused` to false; any later record with the same `tenant_id` and `nonce` sets `nonce_reused` to true.

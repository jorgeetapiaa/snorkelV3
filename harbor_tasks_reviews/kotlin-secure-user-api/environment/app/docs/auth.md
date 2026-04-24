Authentication details

- Password hashing: PBKDF2WithHmacSHA256, 120_000 iterations, 32-byte output, per-user 16-byte random salt. Store base64 salt and hash.
- Token: 32-byte random hex (64 chars), stored in tokens table with 24h expiry.
- Authorization header: `Authorization: Bearer <token>`. Missing/expired/unknown → 401.
- Role-based access enforced in the handler layer.

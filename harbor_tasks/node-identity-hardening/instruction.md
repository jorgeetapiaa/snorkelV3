# Node Identity Hardening — Ensure nodes authenticate cryptographically

You are a platform security engineer hardening node identity in a small Kubernetes-like cluster.

The simulated control plane already terminates TLS, but only the server is authenticated. Any client that can reach the port can talk to the API server as if it were a node. You must change this so that nodes authenticate cryptographically using X.509 certificates and the control plane rejects unauthenticated or malformed node identities.

## What you have

- `/app/server.py` — HTTPS server that listens on `localhost:8443`, presents a server certificate signed by the local CA, and requires clients to present a certificate (mutual TLS). It validates node identity by checking the client certificate subject:
  - Common Name (CN): `system:node:<nodeName>`
  - Organization (O): `system:nodes`
- `/app/client.py` — partially implemented client.
- `/app/pki/` — PKI material:
  - `/app/pki/ca/ca.crt` — CA certificate (public)
  - `/app/pki/ca/ca.key` — CA private key
  - `/app/pki/server/server.crt` and `/app/pki/server/server.key` — server cert/key (already configured)
  - `/app/pki/nodes/` — where your node certs and keys belong

## What to build

1. **Generate a node certificate for `worker1`.**
   - Create a new RSA private key (≥2048 bits) and CSR.
   - Subject:
     - CN: `system:node:worker1`
     - O: `system:nodes`
   - Valid for at least 365 days.
   - Sign the CSR with the provided CA (`pki/ca/ca.crt` + `pki/ca/ca.key`) to produce `worker1.crt`.
   - Store the final artifacts at:
     - `/app/pki/nodes/worker1.key`
     - `/app/pki/nodes/worker1.crt`

2. **Make the client authenticate as `worker1` with mutual TLS.**
   - Build an `ssl.SSLContext` that:
     - Trusts the CA at `pki/ca/ca.crt` for server verification.
     - Presents the client cert/key at `pki/nodes/worker1.crt` and `pki/nodes/worker1.key`.
   - Connect to `https://localhost:8443`.
   - Send a simple HTTP GET (e.g., `GET / HTTP/1.1` with `Host: localhost`).
   - Read and print the server response.

3. **Harden the path.**
   - Connections without a client cert, with a cert from a different CA, or with the wrong subject must fail the handshake or be rejected by the server.
   - The only successful path should be the `worker1` identity you create and use.

## Constraints

- Do not modify `server.py`.
- Use absolute or clearly rooted paths under `/app` (e.g., `pki/ca/ca.crt`, `pki/nodes/worker1.crt`).
- Work must run with:
  - `python3 server.py`
  - `python3 client.py`
- Keep all work local (no external CAs or network calls).

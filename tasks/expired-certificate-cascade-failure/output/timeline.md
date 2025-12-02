# Incident Timeline
- 2024-09-18T02:12:58Z ingress-gateway: first-5xx-spike — External clients see 502 errors on /v1/login as upstream auth-service TLS handshakes fail
- 2024-09-18T02:13:07Z auth-service: tls-handshake-failures — Server reports x509: certificate has expired when edge-proxy attempts mTLS
- 2024-09-18T02:13:20Z edge-proxy: backend-tls-errors — s_client to auth.internal.example.com shows certificate has expired and handshake aborts
- 2024-09-18T02:13:45Z payments-service: auth-calls-timeout — Token exchange to auth-service times out due to TLS failures, causing payment auth errors
- 2024-09-18T02:14:10Z user-service: auth-dependency-failures — Session refresh calls to auth-service fail certificate verification and degrade profile APIs
- 2024-09-18T02:14:42Z ingress-gateway: incident-ack — On-call correlates 5xx surge to auth-service TLS expiry and declares incident
- 2024-09-18T02:15:00Z auth-service: cert-expired — Certificate for CN auth.internal.example.com passes not_after and is rejected by clients
- 2024-09-18T02:24:30Z auth-service: cert-rotated — New certificate deployed and service reloaded; TLS handshakes succeed
- 2024-09-18T02:26:05Z ingress-gateway: recovery — 5xx rates fall to baseline as downstream services regain auth connectivity
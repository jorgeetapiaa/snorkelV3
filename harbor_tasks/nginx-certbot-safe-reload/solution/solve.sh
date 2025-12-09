#!/bin/bash
# Expert-authored solution: set up safe reload, atomic vhost deploy, and postmortem.
set -euo pipefail

# 1) Implement nginx_safe_reload.sh
cat >/usr/local/bin/nginx_safe_reload.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if ! nginx -t; then
  echo "nginx config test failed; aborting reload" >&2
  exit 1
fi

nginx -s reload
EOF
chmod +x /usr/local/bin/nginx_safe_reload.sh

# 2) Implement deploy_vhost.sh using atomic writes
cat >/usr/local/bin/deploy_vhost.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

VHOST_PATH="/etc/nginx/conf.d/app.conf"
TMP_PATH="${VHOST_PATH}.tmp"

# Read vhost config from stdin into a temporary file
cat > "${TMP_PATH}"

# Atomically move into place
mv "${TMP_PATH}" "${VHOST_PATH}"
EOF
chmod +x /usr/local/bin/deploy_vhost.sh

# 3) Certbot deploy hook uses the safe reload script
mkdir -p /etc/letsencrypt/renewal-hooks/deploy

cat >/etc/letsencrypt/renewal-hooks/deploy/nginx-reload.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

/usr/local/bin/nginx_safe_reload.sh
EOF
chmod +x /etc/letsencrypt/renewal-hooks/deploy/nginx-reload.sh

# 4) Postmortem
cat >/app/postmortem.md <<'EOF'
# Root cause
A partially written Nginx vhost file under /etc/nginx/conf.d was picked up by a wildcard
include during an automatic reload triggered by certbot. The incomplete config broke the
upstream definition and caused HTTP 502 Bad Gateway responses.

# Impact
Users hitting the primary HTTPS vhost experienced HTTP 502 errors for a period of time after
the certbot renewal job triggered an unsafe Nginx reload. Requests intermittently failed
even though the upstream application was still healthy.

# Timeline
- 23:50: System healthy; Nginx serving traffic normally.
- 23:52: certbot renewal job starts and updates certificates.
- 23:53: certbot deploy hook calls "nginx -s reload" while a vhost file is only partially
  written to /etc/nginx/conf.d.
- 00:00: 502 errors begin appearing in Nginx access logs; error.log shows upstream/config
  errors related to the broken vhost.
- 00:10+: Engineer investigates logs and config, identifies partially written vhost and
  unsafe reload behavior, and implements a safe reload gate and atomic writes.

# Detection
The issue was detected via spikes in HTTP 502 responses in Nginx logs and (in a real system)
would also be caught by monitoring and alerts on 5xx error rates and failed health checks.

# Preventive measures
- Gate all Nginx reloads behind a successful "nginx -t" via nginx_safe_reload.sh so invalid
  config cannot be reloaded.
- Use atomic writes (temporary file + mv) when deploying vhost configs so Nginx never
  observes half-written configuration files.
- Ensure certbot renewal hooks call the safe reload script instead of invoking "nginx -s
  reload" directly.
- Consider adding automated configuration validation in CI and stronger monitoring/alerts
  on Nginx reload failures.
EOF

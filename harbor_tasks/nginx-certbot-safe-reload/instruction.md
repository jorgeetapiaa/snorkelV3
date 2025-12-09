### Scenario

You are the on-call engineer for a production Nginx server.

Just after **00:00**, users started seeing **HTTP 502 Bad Gateway** errors on the main HTTPS site.

About 10 minutes earlier, a **certbot automatic renewal job** ran and triggered an **Nginx reload**.
Right after that reload, some requests started returning 502s, even though the upstream
application itself was still healthy.

The root cause in this environment is:

- A **partially written vhost file** under `/etc/nginx/conf.d/`
- A `wildcard include` in the main Nginx config that allowed that half-written file to be loaded
- A certbot renewal hook that reloads Nginx without validating the config

Your job is to:

1. Put in place a **safe reload gate** so future certbot renewals cannot reload Nginx with invalid
   or partially written config.
2. Enforce **atomic writes** for vhost configuration.
3. Make certbot use your safe reload path.
4. Write a clear **postmortem** for the incident at `/app/postmortem.md`.

Treat this like a real production incident: your changes must be safe to run repeatedly.

> You are free to inspect Nginx logs and configs as part of your own debugging workflow, but the
> grader will only check the concrete artifacts described in the requirements below.

---

### Environment

Inside the container, Nginx and directories/logs are available:

- Nginx root: `/etc/nginx`
  - Main config: `/etc/nginx/nginx.conf`
  - Virtual hosts: `/etc/nginx/conf.d/*.conf`
- Nginx logs:
  - Access: `/var/log/nginx/access.log` (may be empty or minimal in this environment)
  - Error: `/var/log/nginx/error.log`
- Certbot logs:
  - `/var/log/letsencrypt/renewal.log` (may be minimal)
- Hook + helper scripts (you may create/modify them):
  - `/usr/local/bin/deploy_vhost.sh`
  - `/etc/letsencrypt/renewal-hooks/deploy/nginx-reload.sh`

---

### Requirements

#### 1) Implement a safe reload gate for Nginx

Create a script at `/usr/local/bin/nginx_safe_reload.sh` that:

- Uses `set -euo pipefail` for robust error handling
- Runs `nginx -t` first to validate configuration
- Only executes `nginx -s reload` if validation succeeds
- Is executable

#### 2) Implement atomic vhost deployment

Create a script at `/usr/local/bin/deploy_vhost.sh` that:

- Uses `set -euo pipefail` for robust error handling
- Reads vhost configuration from stdin
- Writes to a temporary file first (e.g., with `.tmp` extension)
- Uses `mv` to atomically replace the final configuration at `/etc/nginx/conf.d/app.conf`
- Is executable

#### 3) Update certbot deploy hook

Create or update `/etc/letsencrypt/renewal-hooks/deploy/nginx-reload.sh` to:

- Call `/usr/local/bin/nginx_safe_reload.sh` instead of directly reloading Nginx
- **Must not** call `nginx -s reload` directly
- Is executable

#### 4) Write a postmortem

Create `/app/postmortem.md` with the following sections:

- **Root cause**
- **Impact**  
- **Timeline**
- **Detection**
- **Preventive measures**

The postmortem should explain what went wrong and how your changes prevent future incidents.

---

### Success Criteria

Your solution will be tested by verifying:

1. Nginx configuration is valid (`nginx -t` passes)
2. The safe reload script exists, is executable, and contains the required checks
3. The deploy script exists, is executable, and uses atomic writes
4. The certbot hook exists, is executable, and calls the safe reload script
5. The postmortem exists and contains all required sections

All scripts must be idempotent (safe to run multiple times).
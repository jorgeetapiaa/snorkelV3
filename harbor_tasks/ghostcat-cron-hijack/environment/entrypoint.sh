#!/bin/sh
set -e

# Re-create top-level links so tests can find artifacts despite the /app bind mount.
ln -sfn /app/tasks/ghostcat-cron-hijack/payload_lab /app/payload_lab
ln -sfn /app/tasks/ghostcat-cron-hijack/sentinel /app/sentinel

exec "$@"

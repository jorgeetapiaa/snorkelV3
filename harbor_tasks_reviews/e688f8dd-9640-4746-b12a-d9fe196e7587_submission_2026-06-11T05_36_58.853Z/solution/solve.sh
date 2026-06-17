#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORE="/app/src/JwsAudit.Core"

cp "${SCRIPT_DIR}/fixed/SigningInput.cs" "${CORE}/SigningInput.cs"
cp "${SCRIPT_DIR}/fixed/KeySelector.cs" "${CORE}/KeySelector.cs"
cp "${SCRIPT_DIR}/fixed/AuditHash.cs" "${CORE}/AuditHash.cs"
cp "${SCRIPT_DIR}/fixed/IngestService.cs" "${CORE}/IngestService.cs"
cp "${SCRIPT_DIR}/fixed/Store.cs" "${CORE}/Store.cs"
cp "${SCRIPT_DIR}/fixed/ExportService.cs" "${CORE}/ExportService.cs"

bash /app/scripts/rebuild.sh

mkdir -p /app/data /app/output
rm -f /app/data/jws.db
/app/bin/jws-ingest --db /app/data/jws.db --events /app/fixtures/public/sample_events.jsonl
/app/bin/jws-export --db /app/data/jws.db --tenant-id TEN-DEMO --out /app/output/jws-rotation-audit.json

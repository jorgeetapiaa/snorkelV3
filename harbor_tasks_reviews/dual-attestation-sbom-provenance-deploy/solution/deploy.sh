#!/bin/bash
set -e
python3 /app/verifier.py
if [ $? -ne 0 ]; then
  exit 1
fi
rm -rf /app/deployed
mkdir -p /app/deployed
cp -r /app/build_output/. /app/deployed/
python3 << 'PY'
import hashlib
import json
import os
from pathlib import Path
from collections import OrderedDict
current_time = Path("/app/current_time.txt").read_text().strip() or "2025-06-15T12:00:00Z"
paths = {}
for f in sorted(Path("/app/deployed").rglob("*")):
    if f.is_file():
        rel = str(f.relative_to(Path("/app/deployed"))).replace("\\", "/")
        paths[rel] = hashlib.sha256(f.read_bytes()).hexdigest().lower()
paths = dict(sorted(paths.items()))
canonical = "".join(p + "\0" + paths[p] + "\n" for p in paths).encode("utf-8")
manifest_sha256 = hashlib.sha256(canonical).hexdigest().lower()
manifest_sha512 = hashlib.sha512(canonical).hexdigest().lower()
file_count = len(paths)
sbom_sha256 = hashlib.sha256(Path("/app/sbom.json").read_bytes()).hexdigest().lower()
provenance_sha256 = hashlib.sha256(Path("/app/provenance.json").read_bytes()).hexdigest().lower()
nonce = os.urandom(32).hex().lower()
if nonce == "0" * 64:
    nonce = "1" + nonce[1:]
provenance = json.loads(Path("/app/provenance.json").read_text())
receipt = OrderedDict([
    ("version", 1),
    ("deploy_nonce", nonce),
    ("sbom_sha256", sbom_sha256),
    ("provenance_sha256", provenance_sha256),
    ("deploy_timestamp_iso8601", current_time),
    ("manifest_sha256", manifest_sha256),
    ("manifest_sha512", manifest_sha512),
    ("build_output_file_count", file_count),
])
if "builder_id" in provenance:
    receipt["builder_id"] = provenance["builder_id"]
receipt.update((k, paths[k]) for k in sorted(paths.keys()))
Path("/app/deploy_receipt").write_text(json.dumps(receipt, indent=2, sort_keys=False))
PY
openssl dgst -sha256 -sign /app/keys/signing.key -out /app/deploy_receipt.sig /app/deploy_receipt
python3 /app/receipt_verifier.py
if [ $? -ne 0 ]; then
  exit 1
fi
python3 -c "
import hashlib
import json
from pathlib import Path
current_time = Path('/app/current_time.txt').read_text().strip() or '2025-06-15T12:00:00Z'
verification_result_sha256 = hashlib.sha256(Path('/app/verification_result.json').read_bytes()).hexdigest().lower()
receipt_sha256 = hashlib.sha256(Path('/app/deploy_receipt').read_bytes()).hexdigest().lower()
Path('/app/audit_trail.json').write_text(json.dumps({
    'steps': [
        {'step': 'verifier', 'success': True, 'timestamp_iso8601': current_time, 'verification_result_sha256': verification_result_sha256},
        {'step': 'deploy', 'success': True, 'timestamp_iso8601': current_time, 'receipt_sha256': receipt_sha256, 'previous_step_sha256': verification_result_sha256},
        {'step': 'receipt_verifier', 'success': True, 'timestamp_iso8601': current_time, 'previous_step_sha256': receipt_sha256},
    ],
    'deploy_timestamp_iso8601': current_time,
}, indent=2))
"
python3 /app/audit_trail_verifier.py
if [ $? -ne 0 ]; then
  exit 1
fi

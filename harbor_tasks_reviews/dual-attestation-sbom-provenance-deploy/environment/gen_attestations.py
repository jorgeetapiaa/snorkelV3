import hashlib
import json
from pathlib import Path

build_out = Path("/app/build_output")
components = []
for f in sorted(build_out.rglob("*")):
    if f.is_file():
        rel = str(f.relative_to(build_out)).replace("\\", "/")
        h = hashlib.sha256(f.read_bytes()).hexdigest().lower()
        components.append({"path": rel, "sha256": h})
components.sort(key=lambda c: c["path"])
sbom = {"version": 1, "components": components}
Path("/app/sbom.json").write_text(json.dumps(sbom, indent=2, sort_keys=True))
sbom_sha256 = hashlib.sha256(Path("/app/sbom.json").read_bytes()).hexdigest().lower()
sbom_sha512 = hashlib.sha512(Path("/app/sbom.json").read_bytes()).hexdigest().lower()
# Validity window: current_time.txt is set to 2025-06-15T12:00:00Z in Dockerfile
# Materials must be in same order as SBOM components (by path)
materials = [{"path": c["path"], "sha256": c["sha256"]} for c in components]
provenance = {
    "version": 1,
    "not_before": "2025-06-15T11:00:00Z",
    "not_after": "2025-06-15T13:00:00Z",
    "materials": materials,
    "subject": {"name": "build", "digest": {"sha256": sbom_sha256, "sha512": sbom_sha512}},
    "builder_id": "builder-1",
}
Path("/app/provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True))

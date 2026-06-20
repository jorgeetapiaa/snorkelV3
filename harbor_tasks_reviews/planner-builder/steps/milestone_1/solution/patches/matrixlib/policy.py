from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from datetime import date


@dataclass(frozen=True)
class Decision:
    fields: dict[str, str]
    position: int


def parse_handbook(path: Path) -> list[Decision]:
    text = path.read_text(encoding="utf-8")
    decisions = []
    start = "BEGIN OPERATIVE DECISION\n"
    end = "\nEND OPERATIVE DECISION"
    cursor = 0
    while True:
        i = text.find(start, cursor)
        if i < 0:
            break
        j = text.find(end, i + len(start))
        if j < 0:
            raise ValueError("unterminated operative decision")
        fields = {}
        for line in text[i + len(start) : j].splitlines():
            if not line.strip():
                continue
            if ":" not in line:
                raise ValueError("malformed operative decision line")
            k, v = line.split(":", 1)
            fields[k.strip()] = v.strip()
        required = {"Decision-ID", "Effective", "Kind", "Supersedes"}
        if not required.issubset(fields):
            raise ValueError("operative decision missing required field")
        date.fromisoformat(fields["Effective"])
        decisions.append(Decision(fields, i))
        cursor = j + len(end)
    ids = [d.fields["Decision-ID"] for d in decisions]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate operative decision id")
    return decisions


def effective_decisions(decisions: list[Decision]) -> list[Decision]:
    by_id = {d.fields["Decision-ID"]: d for d in decisions}
    superseded = set()
    for d in decisions:
        parent = d.fields["Supersedes"]
        if parent != "NONE":
            if parent not in by_id:
                raise ValueError(f"unknown superseded decision: {parent}")
            superseded.add(parent)
    return sorted(
        (d for d in decisions if d.fields["Decision-ID"] not in superseded),
        key=lambda d: (d.fields["Effective"], d.position, d.fields["Decision-ID"]),
    )


def policy_model(path: Path) -> dict:
    active = effective_decisions(parse_handbook(path))
    revisions = [d for d in active if d.fields["Kind"] == "policy_revision"]
    if len(revisions) != 1:
        raise ValueError("expected one effective policy revision")
    targets = []
    backend_overrides = []
    failure_waivers = []
    marker_env = {}
    ordering = {}
    namespace = None
    for d in active:
        f = d.fields
        kind = f["Kind"]
        if kind == "target_set":
            targets = [x.strip() for x in f["Targets"].split(",") if x.strip()]
        elif kind == "backend_override":
            backend_overrides.append(
                {
                    "backend": f["Backend"],
                    "python": f["Python"],
                    "platform": f["Platform"],
                    "action": f["Action"],
                    "reason": f["Reason"],
                }
            )
        elif kind == "failure_waiver":
            failure_waivers.append(
                {
                    "package": f["Package"],
                    "version": f["Version"],
                    "python": f["Python"],
                    "platform": f["Platform"],
                    "failure_code": f["Failure-Code"],
                    "action": f["Action"],
                }
            )
        elif kind == "marker_environment":
            marker_env = {
                "linux_x86_64": {
                    "platform_system": f["Linux-System"],
                    "platform_machine": f["Linux-Machine"],
                },
                "macos_arm64": {
                    "platform_system": f["MacOS-System"],
                    "platform_machine": f["MacOS-Machine"],
                },
            }
        elif kind == "ordering":
            ordering = {
                "ready_tie_break": f["Ready-Tie-Break"],
                "target_order": f["Target-Order"],
            }
        elif kind == "cache_namespace":
            namespace = f["Namespace"]
    if not targets or not marker_env or not ordering or not namespace:
        raise ValueError("incomplete effective policy")
    return {
        "revision": revisions[0].fields["Revision"],
        "targets": targets,
        "backend_overrides": sorted(
            backend_overrides, key=lambda x: (x["backend"], x["python"], x["platform"])
        ),
        "failure_waivers": sorted(
            failure_waivers,
            key=lambda x: (
                x["package"],
                x["version"],
                x["python"],
                x["platform"],
                x["failure_code"],
            ),
        ),
        "marker_environment": marker_env,
        "ordering": ordering,
        "cache_namespace": namespace,
    }

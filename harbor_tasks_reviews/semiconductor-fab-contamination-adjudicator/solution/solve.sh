#!/usr/bin/env bash
set -euo pipefail

TARGET="/workspace/semiconductor_fab_contamination_adjudicator.py"
mkdir -p /workspace

cat > "$TARGET" <<'PY'
#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def die(msg: str) -> None:
    sys.stderr.write(f"ERROR: {msg}\n")
    sys.exit(1)


def rh(v: float, places: int) -> float:
    q = Decimal(1).scaleb(-places)
    return float(Decimal(repr(v)).quantize(q, rounding=ROUND_HALF_UP))


def parse_cli(argv: List[str]) -> Tuple[str, str, str]:
    if len(argv) != 8 or argv[1] != "adjudicate":
        die("bad cli")
    seen: Dict[str, str] = {}
    i = 2
    while i < len(argv):
        key = argv[i]
        if key not in {"--events", "--policy", "--output"} or key in seen:
            die("bad cli")
        if i + 1 >= len(argv):
            die("bad cli")
        val = argv[i + 1]
        if not isinstance(val, str) or not val:
            die("bad cli")
        seen[key] = val
        i += 2
    if set(seen.keys()) != {"--events", "--policy", "--output"}:
        die("bad cli")
    return seen["--events"], seen["--policy"], seen["--output"]


def parse_ts(v: Any) -> int:
    if isinstance(v, bool):
        die("invalid timestamp")
    if isinstance(v, int):
        out = v
    elif isinstance(v, str) and v.isdigit():
        out = int(v)
    else:
        die("invalid timestamp")
    if out < 0:
        die("invalid timestamp")
    return out


def parse_num(v: Any, label: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        die(label)
    fv = float(v)
    if not math.isfinite(fv):
        die(label)
    return fv


def parse_non_empty_str(v: Any, label: str) -> str:
    if not isinstance(v, str) or not v:
        die(label)
    return v


def load_policy(path: Path) -> Dict[str, Any]:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        die("malformed policy")
    if not isinstance(obj, dict):
        die("malformed policy")
    if obj.get("format") != 1:
        die("unsupported policy format")
    if not isinstance(obj.get("max_sample_age_sec"), int) or obj["max_sample_age_sec"] <= 0:
        die("invalid policy")
    if set(obj.keys()) != {"format", "max_sample_age_sec", "products", "recipes", "chambers"}:
        die("invalid policy")
    if not isinstance(obj.get("products"), dict) or not isinstance(obj.get("recipes"), dict):
        die("invalid policy")
    if not obj["products"] or not obj["recipes"]:
        die("invalid policy")
    chambers = obj.get("chambers")
    if (
        not isinstance(chambers, list)
        or not chambers
        or len(set(chambers)) != len(chambers)
        or any(not isinstance(x, str) or not x for x in chambers)
    ):
        die("invalid policy")
    chamber_set = set(chambers)
    for prod, p in obj["products"].items():
        if not isinstance(prod, str) or not prod:
            die("invalid policy")
        if not isinstance(p, dict):
            die("invalid policy")
        if set(p.keys()) != {"warn_ppc", "hard_ppc", "max_warn_events", "allowed_unpaired_wafers"}:
            die("invalid policy")
        for k in ("warn_ppc", "hard_ppc"):
            p[k] = parse_num(p.get(k), "invalid policy")
        for k in ("max_warn_events", "allowed_unpaired_wafers"):
            if not isinstance(p.get(k), int) or p[k] < 0:
                die("invalid policy")
        if p["warn_ppc"] >= p["hard_ppc"]:
            die("invalid policy")
    for rec, r in obj["recipes"].items():
        if not isinstance(rec, str) or not rec:
            die("invalid policy")
        if not isinstance(r, dict):
            die("invalid policy")
        if set(r.keys()) != {"particle_multiplier"}:
            die("invalid policy")
        r["particle_multiplier"] = parse_num(r.get("particle_multiplier"), "invalid policy")
        if r["particle_multiplier"] <= 0:
            die("invalid policy")
    obj["_chamber_set"] = chamber_set
    return obj


TARGET_KINDS = {
    "lot_started",
    "wafer_processed",
    "particle_sample",
    "recipe_change",
    "chamber_clean_start",
    "chamber_clean_end",
    "lot_finished",
}


def read_events(path: Path) -> List[Tuple[int, Dict[str, Any]]]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        die("input file")
    out: List[Tuple[int, Dict[str, Any]]] = []
    for i, line in enumerate(text.splitlines()):
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
        except Exception:
            die("malformed event line")
        if not isinstance(obj, dict):
            die("malformed event line")
        k = obj.get("kind")
        if not isinstance(k, str):
            die("malformed event line")
        out.append((i, obj))
    return out


def in_clean(ts: int, windows: List[Tuple[int, int]]) -> bool:
    for s, e in windows:
        if s <= ts < e:
            return True
    return False


def main() -> None:
    events_path, policy_path, output_path = parse_cli(sys.argv)
    for pp in (events_path, policy_path, output_path):
        if not os.path.isabs(pp):
            die("absolute path required")
    ep, pp, op = Path(events_path), Path(policy_path), Path(output_path)
    if not ep.is_file() or not pp.is_file():
        die("input file")
    if not op.parent.is_dir():
        die("output directory")

    policy = load_policy(pp)
    events = read_events(ep)

    lots: Dict[str, Dict[str, Any]] = {}
    samples: Dict[str, List[Tuple[int, int, float]]] = {}
    chamber_clean_events: Dict[str, List[Tuple[int, int, str]]] = {}

    for idx, ev in events:
        kind = ev["kind"]
        if kind not in TARGET_KINDS:
            continue
        ts = parse_ts(ev.get("ts"))
        if kind == "lot_started":
            req = {"kind", "ts", "lot_id", "chamber_id", "product", "initial_recipe", "claimed_disposition"}
            if set(ev.keys()) != req:
                die("invalid lot_started")
            lid = parse_non_empty_str(ev["lot_id"], "invalid lot_started")
            if lid in lots:
                die("duplicate lot_started")
            ch = parse_non_empty_str(ev["chamber_id"], "invalid lot_started")
            prod = parse_non_empty_str(ev["product"], "invalid lot_started")
            rec = parse_non_empty_str(ev["initial_recipe"], "invalid lot_started")
            cd = parse_non_empty_str(ev["claimed_disposition"], "invalid lot_started")
            if ch not in policy["_chamber_set"]:
                die("unknown chamber")
            if prod not in policy["products"]:
                die("unknown product")
            if rec not in policy["recipes"]:
                die("unknown recipe")
            if cd not in {"release", "review", "scrap"}:
                die("invalid lot_started")
            lots[lid] = {
                "lot_id": lid, "chamber_id": ch, "product": prod, "initial_recipe": rec, "claimed_disposition": cd,
                "start_ts": ts, "wafer_rows": [], "recipe_changes": [], "finished_ts": None,
            }
        elif kind == "particle_sample":
            req = {"kind", "ts", "chamber_id", "ppc"}
            if set(ev.keys()) != req:
                die("malformed event line")
            ch = parse_non_empty_str(ev["chamber_id"], "malformed event line")
            if ch not in policy["_chamber_set"]:
                die("unknown chamber")
            ppc = parse_num(ev.get("ppc"), "invalid numeric")
            if ppc < 0:
                die("invalid numeric")
            samples.setdefault(ch, []).append((ts, idx, ppc))
        elif kind in {"chamber_clean_start", "chamber_clean_end"}:
            req = {"kind", "ts", "chamber_id"}
            if set(ev.keys()) != req:
                die("malformed event line")
            ch = parse_non_empty_str(ev["chamber_id"], "malformed event line")
            if ch not in policy["_chamber_set"]:
                die("unknown chamber")
            chamber_clean_events.setdefault(ch, []).append((ts, idx, kind))
        elif kind == "wafer_processed":
            req = {"kind", "ts", "lot_id", "chamber_id", "wafer_id", "stage"}
            if set(ev.keys()) != req:
                die("malformed event line")
            lid = parse_non_empty_str(ev["lot_id"], "malformed event line")
            if lid not in lots:
                continue
            ch = parse_non_empty_str(ev["chamber_id"], "malformed event line")
            if ch != lots[lid]["chamber_id"]:
                die("chamber mismatch")
            wid = parse_non_empty_str(ev["wafer_id"], "malformed event line")
            stage = parse_non_empty_str(ev["stage"], "malformed event line")
            if stage not in {"pre", "post"}:
                die("malformed event line")
            lots[lid]["wafer_rows"].append((idx, ts, wid, stage))
        elif kind == "recipe_change":
            req = {"kind", "ts", "lot_id", "to_recipe"}
            if set(ev.keys()) != req:
                die("malformed event line")
            lid = parse_non_empty_str(ev["lot_id"], "malformed event line")
            if lid not in lots:
                continue
            tr = parse_non_empty_str(ev["to_recipe"], "malformed event line")
            if tr not in policy["recipes"]:
                die("unknown recipe")
            lots[lid]["recipe_changes"].append((ts, idx, tr))
        elif kind == "lot_finished":
            req = {"kind", "ts", "lot_id"}
            if set(ev.keys()) != req:
                die("malformed event line")
            lid = parse_non_empty_str(ev["lot_id"], "malformed event line")
            if lid not in lots:
                continue
            if lots[lid]["finished_ts"] is None:
                lots[lid]["finished_ts"] = ts

    for ch in samples:
        samples[ch].sort(key=lambda x: (x[0], x[1]))

    clean_windows: Dict[str, List[Tuple[int, int]]] = {}
    for ch, evs in chamber_clean_events.items():
        evs = sorted(evs, key=lambda x: (x[0], x[1]))
        windows: List[Tuple[int, int]] = []
        open_ts: Optional[int] = None
        for ts, _, kind in evs:
            if kind == "chamber_clean_start":
                if open_ts is None:
                    open_ts = ts
            else:
                if open_ts is not None:
                    windows.append((open_ts, ts))
                    open_ts = None
        if open_ts is not None:
            windows.append((open_ts, 10**18))
        clean_windows[ch] = windows

    lot_out: List[Dict[str, Any]] = []
    chamber_stats: Dict[str, Dict[str, Any]] = {}
    release = review = scrap = ind = 0
    total_known = total_unknown = mismatch = 0

    for lid in sorted(lots.keys()):
        lot = lots[lid]
        product_cfg = policy["products"][lot["product"]]
        rec_changes = sorted(lot["recipe_changes"], key=lambda x: (x[0], x[1]))
        dedup: Dict[Tuple[str, str], Tuple[int, int]] = {}
        wafer_min_ts: Optional[int] = None
        wafer_max_ts: Optional[int] = None
        for file_idx, ts, wid, stage in sorted(lot["wafer_rows"], key=lambda x: x[0]):
            k = (wid, stage)
            if k in dedup:
                continue
            dedup[k] = (ts, file_idx)
            wafer_min_ts = ts if wafer_min_ts is None else min(wafer_min_ts, ts)
            wafer_max_ts = ts if wafer_max_ts is None else max(wafer_max_ts, ts)

        by_wafer: Dict[str, Dict[str, int]] = {}
        for (wid, stage), (ts, _file_idx) in dedup.items():
            by_wafer.setdefault(wid, {})[stage] = ts

        warn = hard = unknown = 0
        paired = 0
        total = len(by_wafer)
        unpaired = 0
        eff_values: List[float] = []
        earliest_hard: Optional[Tuple[int, str]] = None
        earliest_warn: Optional[Tuple[int, str]] = None

        for wid, st in by_wafer.items():
            if "pre" in st and "post" in st and st["post"] >= st["pre"]:
                paired += 1
                eval_ts = st["post"]
            else:
                unpaired += 1
                eval_ts = st.get("post", st.get("pre", 0))

            if in_clean(eval_ts, clean_windows.get(lot["chamber_id"], [])):
                unknown += 1
                continue

            samp = None
            for ts, _, ppc in samples.get(lot["chamber_id"], []):
                if ts <= eval_ts and eval_ts - ts <= policy["max_sample_age_sec"]:
                    samp = (ts, ppc)
            if samp is None:
                unknown += 1
                continue

            recipe = lot["initial_recipe"]
            for cts, _, to_r in rec_changes:
                if cts <= eval_ts:
                    recipe = to_r
            eff = samp[1] * float(policy["recipes"][recipe]["particle_multiplier"])
            eff_values.append(eff)
            total_known += 1

            if eff >= product_cfg["hard_ppc"]:
                hard += 1
                if earliest_hard is None or eval_ts < earliest_hard[0]:
                    earliest_hard = (eval_ts, recipe)
            elif eff >= product_cfg["warn_ppc"]:
                warn += 1
                if earliest_warn is None or eval_ts < earliest_warn[0]:
                    earliest_warn = (eval_ts, recipe)

        total_unknown += unknown
        if hard > 0:
            computed = "scrap"
        elif unknown > 0:
            # Unknown contamination signal takes precedence over threshold-based review.
            computed = "indeterminate"
        elif total == 0:
            # Lots without wafer evidence are routed to manual review, not auto-release.
            computed = "review"
        elif warn > product_cfg["max_warn_events"] or unpaired > product_cfg["allowed_unpaired_wafers"]:
            computed = "review"
        else:
            computed = "release"

        if computed == "scrap":
            scrap += 1
        elif computed == "review":
            review += 1
        elif computed == "indeterminate":
            ind += 1
        else:
            release += 1

        if computed != lot["claimed_disposition"]:
            mismatch += 1

        resp_recipe = earliest_hard[1] if earliest_hard else (earliest_warn[1] if earliest_warn else None)

        if wafer_min_ts is None:
            proc_window = 0
        else:
            end = lot["finished_ts"] if lot["finished_ts"] is not None else wafer_max_ts
            proc_window = max(0, int(end - wafer_min_ts))

        lot_obj = {
            "lot_id": lid,
            "chamber_id": lot["chamber_id"],
            "product": lot["product"],
            "claimed_disposition": lot["claimed_disposition"],
            "computed_disposition": computed,
            "total_wafers": total,
            "paired_wafers": paired,
            "unpaired_wafers": unpaired,
            "warn_exposure_events": warn,
            "hard_exposure_events": hard,
            "unknown_exposure_events": unknown,
            "responsible_recipe": resp_recipe,
            "responsible_chamber": lot["chamber_id"] if (hard > 0 or warn > 0) else None,
            "processing_window_sec": proc_window,
        }
        lot_out.append(lot_obj)

        ch = lot["chamber_id"]
        s = chamber_stats.setdefault(ch, {"lots_seen": 0, "scrap_lots": 0, "review_lots": 0, "indeterminate_lots": 0, "eff": []})
        s["lots_seen"] += 1
        if computed == "scrap":
            s["scrap_lots"] += 1
        elif computed == "review":
            s["review_lots"] += 1
        elif computed == "indeterminate":
            s["indeterminate_lots"] += 1
        s["eff"].extend(eff_values)

    touched_chambers = set(chamber_stats.keys()) | set(samples.keys()) | set(clean_windows.keys())
    chamber_out: List[Dict[str, Any]] = []
    for ch in sorted(touched_chambers):
        s = chamber_stats.setdefault(ch, {"lots_seen": 0, "scrap_lots": 0, "review_lots": 0, "indeterminate_lots": 0, "eff": []})
        if s["eff"]:
            avg = rh(sum(s["eff"]) / len(s["eff"]), 4)
            mx = rh(max(s["eff"]), 4)
        else:
            avg = None
            mx = None
        chamber_out.append({
            "chamber_id": ch,
            "lots_seen": s["lots_seen"],
            "scrap_lots": s["scrap_lots"],
            "review_lots": s["review_lots"],
            "indeterminate_lots": s["indeterminate_lots"],
            "avg_effective_ppc": avg,
            "max_effective_ppc": mx,
        })

    total_lots = len(lot_out)
    summary = {
        "total_lots": total_lots,
        "release": release,
        "review": review,
        "scrap": scrap,
        "indeterminate": ind,
        "claim_mismatch_rate": (rh(mismatch / total_lots, 4) if total_lots else None),
        "known_exposure_events": total_known,
        "unknown_exposure_events": total_unknown,
    }

    payload = {"lots": lot_out, "chambers": chamber_out, "summary": summary}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    report = {
        "format": 1,
        "report_digest": digest,
        "lots": lot_out,
        "chambers": chamber_out,
        "summary": summary,
    }
    op.write_text(json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
PY

chmod +x "$TARGET"

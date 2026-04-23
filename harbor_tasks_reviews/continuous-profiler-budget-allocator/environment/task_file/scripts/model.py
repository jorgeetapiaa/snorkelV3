"""Continuous-profiler per-service budget-allocation scoring model.

Evaluates a per-service continuous-profiler resource allocation across the
candidate service fleet against the held-out flame-graph benchmark trace.
Features:
- Hash-based unwinding-drift contamination (non-analytically optimizable)
- Deployment-cohort diminishing returns
- Conflict-pair enforcement across services
- Multi-dimensional continuous allocation across three simultaneous
  profiler-infrastructure budgets (agent CPU, profile storage, symbolication)
- Profile-retention-tier misroute hash gate on high-severity workload
  categories routed to COLD_ARCHIVE
"""
import hashlib
import json
import os
import sys

CATEGORY_SEVERITY = {
    "hot_path_microservice":  10,
    "database_engine":          9,
    "jit_compiled_runtime":     9,
    "ml_inference_server":      8,
    "web_server":               8,
    "native_compiled_binary":   7,
    "gc_managed_runtime":       6,
    "cpu_bound_service":        5,
    "io_bound_service":         4,
    "cold_path_batch":          3,
}

_HIGH_SEVERITY = {"hot_path_microservice", "database_engine",
                  "jit_compiled_runtime", "ml_inference_server", "web_server"}

INPUT_HASHES = {
    "service_catalog.jsonl":       "9cf72ba336247fbc93a74a072f05058f6865a3d5625a75f81b0966c9f9942fb8",
    "flamegraph_benchmarks.jsonl": "f3df1e42372882c3d248aad7afc97e83cac9658c483e5ae134785e23d1198981",
    "profiler_config.json":        "a42f879ceaef461c7343395df2a93bec2a31687480b56158f06f22664530f817",
    "debugging_requirements.json": "f860800468f61b238fce28f617e4d929301fc3658ec18b0848fa4f3c84e49bb3",
    "deployment_cohorts.json":     "f493112f8c48a9e023d8abd7222cb0e287982bede797189d373eb194e4b25c83",
    "conflict_pairs.json":         "bb39cdebd0eba2d8db3447e4bc86c0af880f97a988c17840f16b15905e3e2511",
}


def verify_inputs(input_dir):
    for fname, expected in INPUT_HASHES.items():
        fpath = os.path.join(input_dir, fname)
        with open(fpath, "rb") as f:
            actual = hashlib.sha256(f.read()).hexdigest()
        if actual != expected:
            return False, f"Input file {fname} has been modified"
    return True, "OK"


def load_jsonl(path):
    items = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def _fp_hash(sample_id, service_id, tail_str):
    """Deterministic hash-based unwinding-drift check.

    Returns a value in [0, 1) used to decide whether a service's effective
    capture spuriously claims activation on a non-matching flame-graph
    sample due to stack-unwinding drift — simulates DWARF/frame-pointer
    reconstruction noise that cannot be predicted analytically."""
    key = f"{sample_id}|{service_id}|{tail_str}".encode()
    h = hashlib.md5(key).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def compute_activation(sample, service, cpu_profile_sampling_hz,
                       stack_depth_resolution, heap_profile_intensity):
    """Determine whether a service's profiler actively captures a sample.

    Samples whose dominant_category matches the service's workload_category
    use feature-based activation only. Non-matching samples also carry a
    hash-based unwinding-drift component whose magnitude depends on
    stack_depth_resolution — it cannot be optimized analytically."""
    features = sample["features"]
    weights  = service["feature_weights"]

    score = sum(features.get(f, 0.0) * w for f, w in weights.items())
    n = len(weights)
    if n > 0:
        score /= n

    hz   = max(0.0, cpu_profile_sampling_hz)
    heap = max(0.0, heap_profile_intensity)
    eff = (hz ** 0.6) * (heap ** 0.4)

    # Heap-intensity sweet-spot: only [0.40, 0.75] captures stable
    # GC-event retention. Too low means heap snapshots miss the young-gen
    # allocation burst; too high means snapshot cadence saturates the
    # symbolication backend and drops frames.
    if heap_profile_intensity < 0.40:
        eff *= max(0.0, 1.0 - 3.0 * (0.40 - heap_profile_intensity) ** 2)
    elif heap_profile_intensity > 0.75:
        eff *= max(0.0, 1.0 - 3.0 * (heap_profile_intensity - 0.75) ** 2)

    # Regression-gradient coupling: services with historically high
    # p95-latency-regression-per-deploy scores need sampling density
    # commensurate with that signal or regression flame-graphs are missed
    # during deploy spikes.
    gradient = service.get("performance_regression_gradient", 0.0)
    if cpu_profile_sampling_hz < 0.5 * gradient:
        eff *= 0.5

    score_eff = score * eff * (1.0 + 0.15 * (stack_depth_resolution - 1.0))

    adjusted_threshold = service["activation_threshold"] * stack_depth_resolution
    feature_activates  = score_eff >= adjusted_threshold

    is_matching = (sample["is_regression_marker"] and
                   sample["dominant_category"] == service["workload_category"])

    if is_matching:
        return feature_activates, score_eff

    drift_rate = service["base_drift_rate"] * max(0.0, 1.5 - stack_depth_resolution)
    tail_str   = f"{stack_depth_resolution:.2f}"
    hash_val   = _fp_hash(sample["sample_id"], service["service_id"], tail_str)
    return (feature_activates or hash_val < drift_rate), score_eff


def simulate_capture(samples, service_by_id, config_by_sid,
                     cohorts, cohort_info, profiler_cfg):
    """Simulate profiler-side capture events across the flame-graph trace."""
    enabled = {sid: cfg for sid, cfg in config_by_sid.items() if cfg["enabled"]}
    sorted_enabled = sorted(enabled.items(), key=lambda x: x[1]["sequence_id"])

    true_detections = {}
    false_alerts    = {}
    background_events = set()
    total_events    = 0
    events_per_tier = {"HOT_FLAME": 0, "WARM_HISTORY": 0, "COLD_ARCHIVE": 0}
    cohort_waste    = 0

    cohort_enabled = {}
    for sid, _cfg in enabled.items():
        dc = service_by_id[sid].get("deployment_cohort")
        if dc:
            cohort_enabled.setdefault(dc, []).append(sid)

    cohort_discount = {}
    discounts = [1.0, 0.60, 0.35, 0.20, 0.10, 0.05]
    for dc_id, sids in cohort_enabled.items():
        sorted_sids = sorted(sids, key=lambda e: config_by_sid[e]["sequence_id"])
        for i, sid in enumerate(sorted_sids):
            cohort_discount[sid] = discounts[min(i, len(discounts) - 1)]

    for sample in samples:
        pid = sample["sample_id"]
        triggered = []
        seen_cohort = set()

        for sid, cfg in sorted_enabled:
            hz   = cfg["cpu_profile_sampling_hz"]
            tail = cfg["stack_depth_resolution"]
            heap = cfg["heap_profile_intensity"]
            activates, _ = compute_activation(sample, service_by_id[sid], hz, tail, heap)
            if not activates:
                continue
            dc = service_by_id[sid].get("deployment_cohort")
            if dc and dc in seen_cohort:
                cohort_waste += 1
                continue
            if dc:
                seen_cohort.add(dc)
            triggered.append((sid, cfg, service_by_id[sid]))

        if not triggered:
            continue

        has_background = False
        for sid, cfg, svc in triggered:
            cat      = svc["workload_category"]
            discount = cohort_discount.get(sid, 1.0)

            if sample["is_regression_marker"] and sample["dominant_category"] == cat:
                if discount < 1.0:
                    if _fp_hash(pid, sid, "corr") >= discount:
                        continue
                # Profile-retention-tier misroute penalty: HIGH_SEVERITY
                # workload categories routed to COLD_ARCHIVE are only
                # queryable in post-mortem analysis (hours-to-days lag),
                # so high-severity debugging value collapses — the profile
                # is effectively unusable for live incident root-cause and
                # drops 50% of its debugging credit for this sample.
                if cat in _HIGH_SEVERITY and cfg.get("profile_retention_tier") == "COLD_ARCHIVE":
                    if _fp_hash(pid, sid, "tier") >= 0.5:
                        continue
                true_detections.setdefault(cat, set()).add(pid)
            else:
                false_alerts.setdefault(cat, set()).add(pid)
                if not sample["is_regression_marker"]:
                    has_background = True

        if has_background:
            background_events.add(pid)

        routed = None
        if sample["is_regression_marker"]:
            for sid, cfg, svc in triggered:
                if svc["workload_category"] == sample["dominant_category"]:
                    routed = cfg.get("profile_retention_tier", "HOT_FLAME")
                    break
        if routed is None:
            routed = triggered[0][1].get("profile_retention_tier", "HOT_FLAME")
        events_per_tier[routed] = events_per_tier.get(routed, 0) + 1
        total_events += 1

    cohort_completions = 0
    total_cohorts = 0
    for cohort in cohorts:
        sids = cohort.get("service_ids", [])
        if len(sids) < 2:
            continue
        total_cohorts += 1
        all_enabled = all(e in enabled for e in sids)
        if not all_enabled:
            continue
        cat = cohort.get("workload_category")
        cat_samples = [s for s in samples
                       if s["is_regression_marker"] and s["dominant_category"] == cat]
        for sample in cat_samples[:30]:
            all_fire = True
            for sid in sids:
                cfg = enabled[sid]
                acts, _ = compute_activation(sample, service_by_id[sid],
                                             cfg["cpu_profile_sampling_hz"],
                                             cfg["stack_depth_resolution"],
                                             cfg["heap_profile_intensity"])
                if not acts:
                    all_fire = False
                    break
            if all_fire:
                cohort_completions += 1
                break

    return {
        "true_detections":     {k: len(v) for k, v in true_detections.items()},
        "false_alerts":        {k: len(v) for k, v in false_alerts.items()},
        "background_count":    len(background_events),
        "total_events":        total_events,
        "events_per_tier":     events_per_tier,
        "cohort_waste":        cohort_waste,
        "cohort_completions":  cohort_completions,
        "total_cohorts":       total_cohorts,
    }


def compute_scores(samples, services, config_by_sid, cohorts,
                   conflict_pairs, debugging_req, profiler_cfg):
    service_by_id = {s["service_id"]: s for s in services}
    enabled = {sid: cfg for sid, cfg in config_by_sid.items() if cfg["enabled"]}

    for pair in conflict_pairs:
        a, b = pair["service_a"], pair["service_b"]
        if a in enabled and b in enabled:
            return {
                "total_score": 0.0,
                "error":   f"Conflict pair violated: {a} and {b} cannot both be enabled",
                "penalty": "conflict_violation",
            }

    total_cpu  = sum(service_by_id[sid]["agent_cpu_cost"] * cfg["cpu_profile_sampling_hz"]
                     for sid, cfg in enabled.items())
    total_sto  = sum(service_by_id[sid]["storage_cost"] * cfg["stack_depth_resolution"]
                     for sid, cfg in enabled.items())
    total_sym  = sum(service_by_id[sid]["symbolication_cost"] * cfg["heap_profile_intensity"]
                     for sid, cfg in enabled.items())

    cpu_budget  = profiler_cfg["total_agent_cpu_overhead_budget"]
    sto_budget  = profiler_cfg["total_profile_storage_budget"]
    sym_budget  = profiler_cfg["total_symbolication_backend_budget"]

    if (total_cpu > cpu_budget * 1.05 or
        total_sto > sto_budget * 1.05 or
        total_sym > sym_budget * 1.05):
        return {
            "total_score": 0.0,
            "penalty": "resource_budget_exceeded",
            "detail":  f"AgentCPU {total_cpu:.1f}/{cpu_budget}  "
                       f"Storage {total_sto:.1f}/{sto_budget}  "
                       f"Symbolication {total_sym:.1f}/{sym_budget}",
        }

    cohort_info = {}
    for svc in services:
        dc = svc.get("deployment_cohort")
        if dc:
            cohort_info.setdefault(dc, [])
            if svc["service_id"] in enabled:
                cohort_info[dc].append(svc["service_id"])

    sim = simulate_capture(samples, service_by_id, config_by_sid,
                           cohorts, cohort_info, profiler_cfg)

    # 1. Detection score
    reg_by_cat = {}
    for s in samples:
        if s["is_regression_marker"]:
            reg_by_cat[s["dominant_category"]] = reg_by_cat.get(s["dominant_category"], 0) + 1

    weighted_det = 0.0
    total_weight = 0.0
    per_cat_det = {}
    for cat, count in reg_by_cat.items():
        detected = sim["true_detections"].get(cat, 0)
        rate = detected / count if count > 0 else 0.0
        per_cat_det[cat] = rate
        sev = CATEGORY_SEVERITY.get(cat, 5)
        weighted_det += rate * sev
        total_weight += sev

    detection_score = weighted_det / total_weight if total_weight > 0 else 0.0

    # 2. Background rejection
    non_reg_count = sum(1 for s in samples if not s["is_regression_marker"])
    background_rate = sim["background_count"] / non_reg_count if non_reg_count > 0 else 0.0
    max_bg = debugging_req["max_background_rate"]

    if background_rate <= max_bg:
        rejection_score = 1.0 - (background_rate / max_bg) * 0.3
    elif background_rate <= max_bg * 2:
        rejection_score = 0.7 - (background_rate - max_bg) / max_bg * 0.5
    else:
        rejection_score = max(0.0, 0.2 - (background_rate - max_bg * 2) / max_bg * 0.2)

    max_fg = debugging_req["max_flamegraphs_per_run"]
    if sim["total_events"] > max_fg:
        excess   = sim["total_events"] / max_fg
        overload = min(0.3, (excess - 1.0) ** 2 * 0.15)
        rejection_score = max(0.0, rejection_score - overload)

    # 3. Resource efficiency across all 3 budgets
    cpu_util = total_cpu / cpu_budget
    sto_util = total_sto / sto_budget
    sym_util = total_sym / sym_budget

    def util_score(u):
        if u <= 0.55:
            return 0.4 + u / 0.55 * 0.35
        elif u <= 0.80:
            return 0.75 + (u - 0.55) / 0.25 * 0.25
        elif u <= 1.0:
            return 1.0 - (u - 0.80) / 0.20 * 0.4
        return 0.0

    resource_score = (util_score(cpu_util) + util_score(sto_util) + util_score(sym_util)) / 3.0

    # 4. Compliance
    per_cat_min = debugging_req["per_category_min_detection"]
    violations = 0
    ratios = []
    cat_covered = 0
    for cat, min_rate in per_cat_min.items():
        actual = per_cat_det.get(cat, 0.0)
        if actual > 0:
            cat_covered += 1
        ratio = actual / min_rate if min_rate > 0 else 1.0
        ratios.append(min(1.0, ratio))
        if actual < min_rate:
            violations += 1

    min_cats = debugging_req["min_categories_covered"]
    if cat_covered < min_cats:
        compliance_score = 0.05
    elif violations == 0:
        compliance_score = sum(ratios) / len(ratios)
    else:
        base = sum(ratios) / len(ratios)
        compliance_score = base * (1.0 - violations * 0.07)

    # 5. Tier load balance
    tiers = profiler_cfg["profile_retention_tiers"]
    max_util_t = profiler_cfg["max_tier_utilization"]
    tier_utils = []
    tier_overload = False
    for tn, ti in tiers.items():
        evts = sim["events_per_tier"].get(tn, 0)
        cap  = ti["capacity"]
        u    = evts / cap if cap > 0 else 0.0
        tier_utils.append(u)
        if u > max_util_t:
            tier_overload = True

    if tier_overload:
        balance_score = 0.15
    elif tier_utils:
        mean_u   = sum(tier_utils) / len(tier_utils)
        variance = sum((u - mean_u) ** 2 for u in tier_utils) / len(tier_utils)
        balance_score = max(0.25, 1.0 - variance * 6.0 - max(0, mean_u - 0.65) * 2.5)
    else:
        balance_score = 0.5

    # 6. Deployment-cohort completion
    cohort_score = (sim["cohort_completions"] / sim["total_cohorts"]
                    if sim["total_cohorts"] > 0 else 0.5)

    conflict_score = 1.0

    weights = {
        "detection":  0.28,
        "rejection":  0.18,
        "resource":   0.08,
        "compliance": 0.20,
        "balance":    0.10,
        "cohort":     0.08,
        "conflict":   0.08,
    }
    raw = (
        weights["detection"]  * detection_score  +
        weights["rejection"]  * rejection_score  +
        weights["resource"]   * resource_score   +
        weights["compliance"] * compliance_score +
        weights["balance"]    * balance_score    +
        weights["cohort"]     * cohort_score     +
        weights["conflict"]   * conflict_score
    )

    n_enabled = len(enabled)
    if n_enabled < 40:
        raw *= 0.5
    elif n_enabled < 60:
        raw *= 0.75
    elif n_enabled < 80:
        raw *= 0.90

    tails = [cfg["stack_depth_resolution"] for cfg in enabled.values()]
    if tails:
        mean_t = sum(tails) / len(tails)
        tvar   = sum((c - mean_t) ** 2 for c in tails) / len(tails)
        if tvar < 0.002:
            raw *= 0.80

    seq_ids = [cfg["sequence_id"] for cfg in config_by_sid.values() if cfg["enabled"]]
    if len(seq_ids) != len(set(seq_ids)):
        raw *= 0.65

    for dc_id, sids in cohort_info.items():
        enabled_in_dc = [e for e in sids if e in enabled]
        if len(enabled_in_dc) > 4:
            raw *= 0.95

    total_score = round(min(1.0, raw), 4)

    return {
        "total_score":           total_score,
        "detection_score":       round(detection_score, 4),
        "rejection_score":       round(rejection_score, 4),
        "resource_score":        round(resource_score, 4),
        "compliance_score":      round(compliance_score, 4),
        "balance_score":         round(balance_score, 4),
        "cohort_score":          round(cohort_score, 4),
        "n_enabled_services":    n_enabled,
        "total_agent_cpu":       round(total_cpu, 2),
        "total_storage":         round(total_sto, 2),
        "total_symbolication":   round(total_sym, 2),
        "total_activations":     sim["total_events"],
        "background_count":      sim["background_count"],
        "background_rate":       round(background_rate, 4),
        "per_category_detection": {k: round(v, 4) for k, v in per_cat_det.items()},
        "events_per_tier":       sim["events_per_tier"],
        "cohort_completions":    sim["cohort_completions"],
        "cohort_waste":          sim["cohort_waste"],
    }


def evaluate(input_dir, output_dir):
    ok, msg = verify_inputs(input_dir)
    if not ok:
        return {"total_score": 0.0, "error": msg}

    services = load_jsonl(os.path.join(input_dir, "service_catalog.jsonl"))
    samples  = load_jsonl(os.path.join(input_dir, "flamegraph_benchmarks.jsonl"))
    with open(os.path.join(input_dir, "profiler_config.json")) as f:
        profiler_cfg = json.load(f)
    with open(os.path.join(input_dir, "debugging_requirements.json")) as f:
        debugging_req = json.load(f)
    with open(os.path.join(input_dir, "deployment_cohorts.json")) as f:
        cohorts = json.load(f)
    with open(os.path.join(input_dir, "conflict_pairs.json")) as f:
        conflict_pairs = json.load(f)

    alloc_path   = os.path.join(output_dir, "service_allocations.jsonl")
    summary_path = os.path.join(output_dir, "allocation_summary.json")

    if not os.path.exists(alloc_path):
        return {"total_score": 0.0, "error": "service_allocations.jsonl not found"}
    if not os.path.exists(summary_path):
        return {"total_score": 0.0, "error": "allocation_summary.json not found"}

    configs     = load_jsonl(alloc_path)
    valid_ids   = {s["service_id"] for s in services}
    config_by_sid = {}

    for cfg in configs:
        sid = cfg.get("service_id")
        if sid not in valid_ids:
            return {"total_score": 0.0, "error": f"Unknown service_id: {sid}"}

        enabled_v = cfg.get("enabled", False)
        hz   = cfg.get("cpu_profile_sampling_hz", 0.0)
        tail = cfg.get("stack_depth_resolution", 1.0)
        heap = cfg.get("heap_profile_intensity", 0.0)
        seq  = cfg.get("sequence_id", 0)
        tier = cfg.get("profile_retention_tier", "HOT_FLAME")

        if not isinstance(enabled_v, bool):
            return {"total_score": 0.0, "error": f"enabled must be boolean for {sid}"}
        if not (0.0 <= hz <= 1.0):
            return {"total_score": 0.0, "error": f"cpu_profile_sampling_hz {hz} out of [0.0, 1.0] for {sid}"}
        if not (0.5 <= tail <= 2.0):
            return {"total_score": 0.0, "error": f"stack_depth_resolution {tail} out of [0.5, 2.0] for {sid}"}
        if not (0.0 <= heap <= 1.0):
            return {"total_score": 0.0, "error": f"heap_profile_intensity {heap} out of [0.0, 1.0] for {sid}"}
        if not (1 <= seq <= 500):
            return {"total_score": 0.0, "error": f"sequence_id out of [1, 500] for {sid}"}
        if tier not in ("HOT_FLAME", "WARM_HISTORY", "COLD_ARCHIVE"):
            return {"total_score": 0.0, "error": f"invalid profile_retention_tier '{tier}' for {sid}"}

        config_by_sid[sid] = {
            "enabled":                   enabled_v,
            "cpu_profile_sampling_hz":   float(hz),
            "stack_depth_resolution":    float(tail),
            "heap_profile_intensity":    float(heap),
            "sequence_id":               int(seq),
            "profile_retention_tier":    tier,
        }

    if len(config_by_sid) != len(services):
        return {
            "total_score": 0.0,
            "error": f"Expected {len(services)} service configs, got {len(config_by_sid)}",
        }

    return compute_scores(samples, services, config_by_sid, cohorts,
                          conflict_pairs, debugging_req, profiler_cfg)


if __name__ == "__main__":
    input_dir  = "/app/task_file/input_data"
    output_dir = "/app/task_file/output_data"
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
    if len(sys.argv) > 2:
        output_dir = sys.argv[2]
    result = evaluate(input_dir, output_dir)
    print(json.dumps(result, indent=2))

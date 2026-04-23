"""Federated-learning client-resource allocation scoring model.

Evaluates a per-client federated-learning training-resource allocation across
the candidate-device fleet against the held-out validation suite. Features:
- Hash-based gradient-aggregation drift contamination (non-analytically optimizable)
- Training-cohort diminishing returns
- Conflict-pair enforcement across client categories
- Multi-dimensional continuous allocation across three simultaneous FL budgets
- Round-tier-misroute hash gate on high-severity categories routed to SLOW_ROUND
"""
import hashlib
import json
import os
import sys

CATEGORY_SEVERITY = {
    "medical_device":    10,
    "financial_edge":     9,
    "automotive_ecu":     9,
    "industrial_plc":     8,
    "smart_meter":        8,
    "laptop_enterprise":  7,
    "iot_gateway":        6,
    "home_hub":           5,
    "tablet":             4,
    "mobile_phone":       3,
}

_HIGH_SEVERITY = {"medical_device", "financial_edge", "automotive_ecu",
                  "industrial_plc", "smart_meter"}

INPUT_HASHES = {
    "fl_clients.jsonl":              "fb4dd9aa47f9438b9b4236a4d73b722c65ff8486cc091dc1ba77f14ed81c2bdc",
    "validation_benchmarks.jsonl":   "d17cc4720ea37cdbd4cf4bd44d659a7e1982979b10ab65a908fcc186f80bdc60",
    "coordinator_config.json":       "8cd0b2b9a302e36d2c640707f6cd89801a9f9bf9355f6cca38ab8dce2739bbbe",
    "convergence_requirements.json": "beee61cccbb4ce0260e1e44f19084a10d6d3fd6a4205e52d01f066fc383f4237",
    "client_cohorts.json":           "ea784640ba3f6b69e8b3f1c67bdff9b8d99ebb0e162eb81ef3e2ca2db37ccb23",
    "conflict_pairs.json":           "55696a18b8863a9ad33be09e61d363f79e05ca64b2d78aef4146aab8fb9ab4e7",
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


def _fp_hash(example_id, client_id, pw_str):
    """Deterministic hash-based gradient-aggregation drift check.

    Returns a value in [0, 1) used to decide whether a client's local update
    spuriously signals convergence on a non-matching validation example due
    to gradient-aggregation drift — simulates FL aggregation noise that
    cannot be predicted analytically."""
    key = f"{example_id}|{client_id}|{pw_str}".encode()
    h = hashlib.md5(key).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def compute_detection(example, client, local_epochs_fraction,
                      personalization_weight, gradient_clipping_threshold):
    """Determine whether a client's local update signals convergence on a
    validation example.

    Representative examples dominated by the matching client_category use
    feature-based detection only. Non-matching examples also carry a
    hash-based drift component whose magnitude depends on
    personalization_weight — it cannot be optimized analytically."""
    features = example["features"]
    weights  = client["feature_weights"]

    score = sum(features.get(f, 0.0) * w for f, w in weights.items())
    n = len(weights)
    if n > 0:
        score /= n

    # Effective model improvement: concave diminishing returns over epochs & clipping
    eff = (max(0.0, local_epochs_fraction) ** 0.6) * \
          (max(0.0, gradient_clipping_threshold) ** 0.4)

    # Gradient-clipping sweet-spot: stable FedAvg convergence only in [0.40, 0.75].
    # Outside that band the clipping threshold either over-clips meaningful
    # gradients (too aggressive) or fails to tame outlier updates (too loose).
    if gradient_clipping_threshold < 0.40:
        eff *= max(0.0, 1.0 - 3.0 * (0.40 - gradient_clipping_threshold) ** 2)
    elif gradient_clipping_threshold > 0.75:
        eff *= max(0.0, 1.0 - 3.0 * (gradient_clipping_threshold - 0.75) ** 2)

    # Data-heterogeneity-gradient coupling: highly non-IID clients need
    # commensurate local_epochs_fraction or their local model is under-trained.
    grad = client.get("data_heterogeneity_gradient", 0.0)
    if local_epochs_fraction < 0.5 * grad:
        eff *= 0.5

    score_eff = score * eff * (1.0 + 0.15 * (personalization_weight - 1.0))

    adjusted_threshold = client["activation_threshold"] * personalization_weight
    feature_detects    = score_eff >= adjusted_threshold

    is_matching = (example["is_representative"] and
                   example["dominant_category"] == client["client_category"])

    if is_matching:
        return feature_detects, score_eff

    drift_rate = client["base_drift_rate"] * max(0.0, 1.5 - personalization_weight)
    pw_str     = f"{personalization_weight:.2f}"
    hash_val   = _fp_hash(example["example_id"], client["client_id"], pw_str)
    return (feature_detects or hash_val < drift_rate), score_eff


def simulate_rounds(examples, client_by_id, config_by_cli,
                    cohorts, tc_info, coord_cfg):
    """Simulate client-side convergence signals across the validation suite."""
    enabled = {cid: cfg for cid, cfg in config_by_cli.items() if cfg["enabled"]}
    sorted_enabled = sorted(enabled.items(), key=lambda x: x[1]["sequence_id"])

    true_detections   = {}
    false_alerts      = {}
    background_events = set()
    total_updates     = 0
    updates_per_tier  = {"FAST_ROUND": 0, "STANDARD_ROUND": 0, "SLOW_ROUND": 0}
    cohort_waste      = 0

    tc_enabled = {}
    for cid, cfg in enabled.items():
        tc = client_by_id[cid].get("training_cohort")
        if tc:
            tc_enabled.setdefault(tc, []).append(cid)

    tc_discount = {}
    discounts   = [1.0, 0.60, 0.35, 0.20, 0.10, 0.05]
    for tc_id, cids in tc_enabled.items():
        sorted_cids = sorted(cids, key=lambda e: config_by_cli[e]["sequence_id"])
        for i, cid in enumerate(sorted_cids):
            tc_discount[cid] = discounts[min(i, len(discounts) - 1)]

    for example in examples:
        exid = example["example_id"]
        triggered = []
        seen_cohort = set()

        for cid, cfg in sorted_enabled:
            epf = cfg["local_epochs_fraction"]
            pw  = cfg["personalization_weight"]
            gct = cfg["gradient_clipping_threshold"]
            activates, _ = compute_detection(example, client_by_id[cid], epf, pw, gct)
            if not activates:
                continue
            tc = client_by_id[cid].get("training_cohort")
            if tc and tc in seen_cohort:
                cohort_waste += 1
                continue
            if tc:
                seen_cohort.add(tc)
            triggered.append((cid, cfg, client_by_id[cid]))

        if not triggered:
            continue

        has_background = False
        for cid, cfg, cl in triggered:
            cat      = cl["client_category"]
            discount = tc_discount.get(cid, 1.0)

            if example["is_representative"] and example["dominant_category"] == cat:
                if discount < 1.0:
                    if _fp_hash(exid, cid, "corr") >= discount:
                        continue
                # Round-tier misroute penalty: high-severity categories routed
                # to SLOW_ROUND (participates only every Nth round, meant for
                # low-value clients, not priority devices) forfeit 50% of
                # their true-detection credit.
                if cat in _HIGH_SEVERITY and cfg.get("round_tier") == "SLOW_ROUND":
                    if _fp_hash(exid, cid, "tier") >= 0.5:
                        continue
                true_detections.setdefault(cat, set()).add(exid)
            else:
                false_alerts.setdefault(cat, set()).add(exid)
                if not example["is_representative"]:
                    has_background = True

        if has_background:
            background_events.add(exid)

        routed = None
        if example["is_representative"]:
            for cid, cfg, cl in triggered:
                if cl["client_category"] == example["dominant_category"]:
                    routed = cfg.get("round_tier", "FAST_ROUND")
                    break
        if routed is None:
            routed = triggered[0][1].get("round_tier", "FAST_ROUND")
        updates_per_tier[routed] = updates_per_tier.get(routed, 0) + 1
        total_updates += 1

    # Cohort completion
    cohort_completions = 0
    total_cohorts      = 0
    for cohort in cohorts:
        cids = cohort.get("client_ids", [])
        if len(cids) < 2:
            continue
        total_cohorts += 1
        all_enabled = all(e in enabled for e in cids)
        if not all_enabled:
            continue
        cat = cohort.get("client_category")
        cat_examples = [e for e in examples
                        if e["is_representative"] and e["dominant_category"] == cat]
        for example in cat_examples[:30]:
            all_fire = True
            for cid in cids:
                cfg = enabled[cid]
                acts, _ = compute_detection(example, client_by_id[cid],
                                            cfg["local_epochs_fraction"],
                                            cfg["personalization_weight"],
                                            cfg["gradient_clipping_threshold"])
                if not acts:
                    all_fire = False
                    break
            if all_fire:
                cohort_completions += 1
                break

    return {
        "true_detections":    {k: len(v) for k, v in true_detections.items()},
        "false_alerts":       {k: len(v) for k, v in false_alerts.items()},
        "background_count":   len(background_events),
        "total_updates":      total_updates,
        "updates_per_tier":   updates_per_tier,
        "cohort_waste":       cohort_waste,
        "cohort_completions": cohort_completions,
        "total_cohorts":      total_cohorts,
    }


def compute_scores(examples, clients, config_by_cli, cohorts,
                   conflict_pairs, conv_req, coord_cfg):
    client_by_id = {c["client_id"]: c for c in clients}
    enabled      = {cid: cfg for cid, cfg in config_by_cli.items() if cfg["enabled"]}

    for pair in conflict_pairs:
        a, b = pair["client_a"], pair["client_b"]
        if a in enabled and b in enabled:
            return {
                "total_score": 0.0,
                "error":   f"Conflict pair violated: {a} and {b} cannot both be enabled",
                "penalty": "conflict_violation",
            }

    total_compute = sum(client_by_id[cid]["compute_cost"] * cfg["local_epochs_fraction"]
                        for cid, cfg in enabled.items())
    total_bw      = sum(client_by_id[cid]["bandwidth_cost"] * cfg["personalization_weight"]
                        for cid, cfg in enabled.items())
    total_priv    = sum(client_by_id[cid]["privacy_cost"] * cfg["gradient_clipping_threshold"]
                        for cid, cfg in enabled.items())

    compute_budget = coord_cfg["total_server_compute_budget"]
    bw_budget      = coord_cfg["total_communication_bandwidth_budget"]
    priv_budget    = coord_cfg["total_privacy_epsilon_budget"]

    if (total_compute > compute_budget * 1.05 or
        total_bw      > bw_budget      * 1.05 or
        total_priv    > priv_budget    * 1.05):
        return {
            "total_score": 0.0,
            "penalty": "resource_budget_exceeded",
            "detail":  f"Compute {total_compute:.1f}/{compute_budget}  "
                       f"Bw {total_bw:.1f}/{bw_budget}  "
                       f"Privacy {total_priv:.1f}/{priv_budget}",
        }

    tc_info = {}
    for cl in clients:
        tc = cl.get("training_cohort")
        if tc:
            tc_info.setdefault(tc, [])
            if cl["client_id"] in enabled:
                tc_info[tc].append(cl["client_id"])

    sim = simulate_rounds(examples, client_by_id, config_by_cli,
                          cohorts, tc_info, coord_cfg)

    # 1. Detection score
    rep_by_cat = {}
    for e in examples:
        if e["is_representative"]:
            rep_by_cat[e["dominant_category"]] = rep_by_cat.get(e["dominant_category"], 0) + 1

    weighted_det = 0.0
    total_weight = 0.0
    per_cat_det  = {}
    for cat, count in rep_by_cat.items():
        detected = sim["true_detections"].get(cat, 0)
        rate = detected / count if count > 0 else 0.0
        per_cat_det[cat] = rate
        sev = CATEGORY_SEVERITY.get(cat, 5)
        weighted_det += rate * sev
        total_weight += sev

    detection_score = weighted_det / total_weight if total_weight > 0 else 0.0

    # 2. Background rejection
    non_rep_count = sum(1 for e in examples if not e["is_representative"])
    background_rate = sim["background_count"] / non_rep_count if non_rep_count > 0 else 0.0
    max_bg = conv_req["max_background_rate"]

    if background_rate <= max_bg:
        rejection_score = 1.0 - (background_rate / max_bg) * 0.3
    elif background_rate <= max_bg * 2:
        rejection_score = 0.7 - (background_rate - max_bg) / max_bg * 0.5
    else:
        rejection_score = max(0.0, 0.2 - (background_rate - max_bg * 2) / max_bg * 0.2)

    max_updates = conv_req["max_updates_per_round"]
    if sim["total_updates"] > max_updates:
        excess   = sim["total_updates"] / max_updates
        overload = min(0.3, (excess - 1.0) ** 2 * 0.15)
        rejection_score = max(0.0, rejection_score - overload)

    # 3. Resource efficiency across all 3 budgets
    compute_util = total_compute / compute_budget
    bw_util      = total_bw      / bw_budget
    priv_util    = total_priv    / priv_budget

    def util_score(u):
        if u <= 0.55:
            return 0.4 + u / 0.55 * 0.35
        elif u <= 0.80:
            return 0.75 + (u - 0.55) / 0.25 * 0.25
        elif u <= 1.0:
            return 1.0 - (u - 0.80) / 0.20 * 0.4
        return 0.0

    resource_score = (util_score(compute_util) + util_score(bw_util) + util_score(priv_util)) / 3.0

    # 4. Compliance
    per_cat_min = conv_req["per_category_min_detection"]
    violations  = 0
    ratios      = []
    cat_covered = 0
    for cat, min_rate in per_cat_min.items():
        actual = per_cat_det.get(cat, 0.0)
        if actual > 0:
            cat_covered += 1
        ratio = actual / min_rate if min_rate > 0 else 1.0
        ratios.append(min(1.0, ratio))
        if actual < min_rate:
            violations += 1

    min_cat = conv_req["min_categories_covered"]
    if cat_covered < min_cat:
        compliance_score = 0.05
    elif violations == 0:
        compliance_score = sum(ratios) / len(ratios)
    else:
        base = sum(ratios) / len(ratios)
        compliance_score = base * (1.0 - violations * 0.07)

    # 5. Tier load balance
    tiers      = coord_cfg["round_tiers"]
    max_util_t = coord_cfg["max_tier_utilization"]
    tier_utils = []
    tier_overload = False
    for tn, ti in tiers.items():
        updates = sim["updates_per_tier"].get(tn, 0)
        cap     = ti["capacity"]
        u       = updates / cap if cap > 0 else 0.0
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

    # 6. Cohort completion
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

    # Anti-shortcut: personalization_weight uniformity penalty
    pws = [cfg["personalization_weight"] for cfg in enabled.values()]
    if pws:
        mean_pw = sum(pws) / len(pws)
        pw_var  = sum((c - mean_pw) ** 2 for c in pws) / len(pws)
        if pw_var < 0.002:
            raw *= 0.80

    seq_ids = [cfg["sequence_id"] for cfg in config_by_cli.values() if cfg["enabled"]]
    if len(seq_ids) != len(set(seq_ids)):
        raw *= 0.65

    for tc_id, cids in tc_info.items():
        enabled_in_tc = [e for e in cids if e in enabled]
        if len(enabled_in_tc) > 4:
            raw *= 0.95

    total_score = round(min(1.0, raw), 4)

    return {
        "total_score":             total_score,
        "detection_score":         round(detection_score, 4),
        "rejection_score":         round(rejection_score, 4),
        "resource_score":          round(resource_score, 4),
        "compliance_score":        round(compliance_score, 4),
        "balance_score":           round(balance_score, 4),
        "cohort_score":            round(cohort_score, 4),
        "n_enabled_clients":       n_enabled,
        "total_compute":           round(total_compute, 2),
        "total_bandwidth":         round(total_bw, 2),
        "total_privacy":           round(total_priv, 2),
        "total_updates":           sim["total_updates"],
        "background_count":        sim["background_count"],
        "background_rate":         round(background_rate, 4),
        "per_category_detection":  {k: round(v, 4) for k, v in per_cat_det.items()},
        "updates_per_tier":        sim["updates_per_tier"],
        "cohort_completions":      sim["cohort_completions"],
        "cohort_waste":            sim["cohort_waste"],
    }


def evaluate(input_dir, output_dir):
    ok, msg = verify_inputs(input_dir)
    if not ok:
        return {"total_score": 0.0, "error": msg}

    clients  = load_jsonl(os.path.join(input_dir, "fl_clients.jsonl"))
    examples = load_jsonl(os.path.join(input_dir, "validation_benchmarks.jsonl"))
    with open(os.path.join(input_dir, "coordinator_config.json")) as f:
        coord_cfg = json.load(f)
    with open(os.path.join(input_dir, "convergence_requirements.json")) as f:
        conv_req = json.load(f)
    with open(os.path.join(input_dir, "client_cohorts.json")) as f:
        cohorts = json.load(f)
    with open(os.path.join(input_dir, "conflict_pairs.json")) as f:
        conflict_pairs = json.load(f)

    alloc_path   = os.path.join(output_dir, "client_allocations.jsonl")
    summary_path = os.path.join(output_dir, "allocation_summary.json")

    if not os.path.exists(alloc_path):
        return {"total_score": 0.0, "error": "client_allocations.jsonl not found"}
    if not os.path.exists(summary_path):
        return {"total_score": 0.0, "error": "allocation_summary.json not found"}

    configs      = load_jsonl(alloc_path)
    valid_ids    = {c["client_id"] for c in clients}
    config_by_cli = {}

    for cfg in configs:
        cid = cfg.get("client_id")
        if cid not in valid_ids:
            return {"total_score": 0.0, "error": f"Unknown client_id: {cid}"}

        enabled_v = cfg.get("enabled", False)
        pw  = cfg.get("personalization_weight", 1.0)
        epf = cfg.get("local_epochs_fraction", 0.0)
        gct = cfg.get("gradient_clipping_threshold", 0.0)
        sid = cfg.get("sequence_id", 0)
        tier = cfg.get("round_tier", "FAST_ROUND")

        if not isinstance(enabled_v, bool):
            return {"total_score": 0.0, "error": f"enabled must be boolean for {cid}"}
        if not (0.5 <= pw <= 2.0):
            return {"total_score": 0.0, "error": f"personalization_weight {pw} out of [0.5, 2.0] for {cid}"}
        if not (0.0 <= epf <= 1.0):
            return {"total_score": 0.0, "error": f"local_epochs_fraction {epf} out of [0.0, 1.0] for {cid}"}
        if not (0.0 <= gct <= 1.0):
            return {"total_score": 0.0, "error": f"gradient_clipping_threshold {gct} out of [0.0, 1.0] for {cid}"}
        if not (1 <= sid <= 500):
            return {"total_score": 0.0, "error": f"sequence_id out of [1, 500] for {cid}"}
        if tier not in ("FAST_ROUND", "STANDARD_ROUND", "SLOW_ROUND"):
            return {"total_score": 0.0, "error": f"invalid round_tier '{tier}' for {cid}"}

        config_by_cli[cid] = {
            "enabled":                     enabled_v,
            "personalization_weight":      float(pw),
            "local_epochs_fraction":       float(epf),
            "gradient_clipping_threshold": float(gct),
            "sequence_id":                 int(sid),
            "round_tier":                  tier,
        }

    if len(config_by_cli) != len(clients):
        return {
            "total_score": 0.0,
            "error": f"Expected {len(clients)} client configs, got {len(config_by_cli)}",
        }

    return compute_scores(examples, clients, config_by_cli, cohorts,
                          conflict_pairs, conv_req, coord_cfg)


if __name__ == "__main__":
    input_dir  = "/app/task_file/input_data"
    output_dir = "/app/task_file/output_data"
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
    if len(sys.argv) > 2:
        output_dir = sys.argv[2]
    result = evaluate(input_dir, output_dir)
    print(json.dumps(result, indent=2))

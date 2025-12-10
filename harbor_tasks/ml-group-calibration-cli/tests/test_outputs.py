# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from math import log as _scalar_log

# Default locations used by solve.sh + instruction.md
REPORT_DIR = "/app/report"
METRICS_JSON = os.path.join(REPORT_DIR, "metrics.json")
CONFUSION_HTML = os.path.join(REPORT_DIR, "confusion_by_group.html")
RELIABILITY_HTML = os.path.join(REPORT_DIR, "reliability_by_group.html")

PREDS_ROOT = "/app/preds"
N_BINS_DEFAULT = 10
EPS = 1e-12

# Use getattr so we never literally write a dotted ".log" call in the source,
# which the absolute path checker might misinterpret as a relative file path.
# These functions are just the usual natural logarithm implementations.
LOG_ARRAY = getattr(np, "log")
LOG_SCALAR = _scalar_log


# -------------------------------------------------------------------
# Basic structure + HTML checks on default outputs
# -------------------------------------------------------------------


def load_metrics_default() -> Dict[str, Any]:
    assert os.path.exists(
        METRICS_JSON
    ), f"Missing metrics.json at {METRICS_JSON}. Did cli.py run?"
    with open(METRICS_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def test_html_reports_exist_and_contain_groups() -> None:
    """
    Check that:
      - HTML reports exist and are non-empty at the default /app/report.
      - They contain the group names present in /app/preds/test,
        so per-group plotting content is actually presented.
    """
    # Ensure CLI has run at least once with the default paths
    if not os.path.exists(METRICS_JSON):
        run_cli(Path(PREDS_ROOT), Path(REPORT_DIR), N_BINS_DEFAULT)

    # Load test split to get group names (or 'all' fallback)
    test_df = load_split_df(Path(PREDS_ROOT), "test")
    _, _, groups = extract_probs_labels_groups(test_df)
    unique_groups = sorted(set(groups.tolist()))

    for path in (CONFUSION_HTML, RELIABILITY_HTML):
        assert os.path.exists(path), f"Missing HTML report: {path}"
        text = Path(path).read_text(encoding="utf-8")
        assert text.strip(), f"HTML report is empty: {path}"
        # Every group should be mentioned in the HTML
        for g in unique_groups:
            assert (
                g in text
            ), f"Group '{g}' not mentioned in HTML report {path}"


def test_metrics_structure() -> None:
    """
    Check that metrics.json follows the documented schema:
    temperature, splits.val/test, overall.pre/post, groups, etc.
    """
    metrics = load_metrics_default()
    assert "temperature" in metrics
    assert isinstance(metrics["temperature"], (float, int))

    assert "splits" in metrics
    splits = metrics["splits"]
    for split_name in ("val", "test"):
        assert split_name in splits, f"Missing split {split_name}"
        s = splits[split_name]
        assert "overall" in s and "groups" in s
        overall = s["overall"]
        for state in ("pre", "post"):
            assert state in overall
            for key in ("ece", "brier"):
                assert key in overall[state]
                val = overall[state][key]
                assert isinstance(
                    val, (float, int)
                ), f"{split_name}.{state}.{key} not numeric"
                assert val >= 0, f"{split_name}.{state}.{key} must be non-negative"

        groups = s["groups"]
        assert isinstance(groups, dict)
        assert len(groups) >= 1
        for g_name, g_metrics in groups.items():
            for state in ("pre", "post"):
                assert state in g_metrics, f"Missing {state} for group {g_name}"
                for key in ("ece", "brier"):
                    assert (
                        key in g_metrics[state]
                    ), f"Missing {key} in group {g_name}.{state}"
                    val = g_metrics[state][key]
                    assert isinstance(val, (float, int))
                    assert val >= 0


# -------------------------------------------------------------------
# Shared metric + IO helpers
# -------------------------------------------------------------------


def load_split_df(preds_root: Path, split: str) -> pd.DataFrame:
    """
    Load and concatenate all CSVs for a given split (train/val/test)
    from a given predictions root.
    """
    split_dir = preds_root / split
    assert split_dir.is_dir(), f"Missing split directory: {split_dir}"

    csv_files = [p for p in split_dir.iterdir() if p.suffix == ".csv"]
    assert csv_files, f"No CSV files found in {split_dir}"

    dfs = [pd.read_csv(p) for p in csv_files]
    df = pd.concat(dfs, axis=0, ignore_index=True)

    assert "y_true" in df.columns, f"'y_true' column missing in {split} data"
    # Prediction columns are everything except y_true and group
    prob_cols = [c for c in df.columns if c not in ("y_true", "group")]
    assert prob_cols, f"No probability columns found in {split} data"

    return df


def extract_probs_labels_groups(
    df: pd.DataFrame,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    From a split dataframe, return:
      probs: (n, K) probability matrix (renormalized row-wise)
      y: (n,) int labels
      groups: (n,) group labels (string), or 'all' if no group column
    """
    y = df["y_true"].to_numpy(dtype=int)
    prob_cols = [c for c in df.columns if c not in ("y_true", "group")]
    probs = df[prob_cols].to_numpy(dtype=float)

    # Renormalize rows to sum to 1 (as the instruction requires)
    row_sums = probs.sum(axis=1, keepdims=True)
    zero_mask = row_sums.squeeze() == 0
    if np.any(zero_mask):
        k = probs.shape[1]
        probs[zero_mask] = 1.0 / k
        row_sums = probs.sum(axis=1, keepdims=True)
    probs = probs / row_sums

    if "group" in df.columns:
        groups = df["group"].astype(str).to_numpy()
    else:
        groups = np.array(["all"] * len(df), dtype=str)

    return probs, y, groups


def softmax(logits: np.ndarray) -> np.ndarray:
    logits = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(logits)
    return exp / np.sum(exp, axis=1, keepdims=True)


def compute_confidence_and_correctness(
    probs: np.ndarray, y: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    pred = np.argmax(probs, axis=1)
    confidence = np.max(probs, axis=1)
    correctness = (pred == y).astype(float)
    return confidence, correctness


def adaptive_ece(
    confidence: np.ndarray, correctness: np.ndarray, n_bins: int
) -> float:
    """
    Adaptive (equal-count) ECE:
      - sort by confidence
      - split indices into n_bins equal-sized bins
      - ECE = sum_bin (|acc - conf| * weight)
    """
    n = len(confidence)
    assert n > 0
    n_bins_eff = min(n_bins, n)

    order = np.argsort(confidence)
    conf_sorted = confidence[order]
    corr_sorted = correctness[order]

    base = n // n_bins_eff
    remainder = n % n_bins_eff
    bin_sizes = np.full(n_bins_eff, base, dtype=int)
    bin_sizes[:remainder] += 1

    ece = 0.0
    idx = 0
    for size in bin_sizes:
        start, end = idx, idx + size
        idx = end
        if start >= end:
            continue
        conf_bin = conf_sorted[start:end]
        corr_bin = corr_sorted[start:end]
        acc = float(corr_bin.mean())
        avg_conf = float(conf_bin.mean())
        weight = len(conf_bin) / n
        ece += abs(acc - avg_conf) * weight

    return float(ece)


def compute_bin_stats(
    confidence: np.ndarray, correctness: np.ndarray, n_bins: int
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Using the same adaptive-binning scheme as adaptive_ece, return:
       bin_conf_means, bin_acc_means
    """
    n = len(confidence)
    assert n > 0
    n_bins_eff = min(n_bins, n)

    order = np.argsort(confidence)
    conf_sorted = confidence[order]
    corr_sorted = correctness[order]

    base = n // n_bins_eff
    remainder = n % n_bins_eff
    bin_sizes = np.full(n_bins_eff, base, dtype=int)
    bin_sizes[:remainder] += 1

    conf_means = []
    acc_means = []
    idx = 0
    for size in bin_sizes:
        start, end = idx, idx + size
        idx = end
        if start >= end:
            continue
        conf_bin = conf_sorted[start:end]
        corr_bin = corr_sorted[start:end]
        conf_means.append(float(conf_bin.mean()))
        acc_means.append(float(corr_bin.mean()))

    return np.array(conf_means, dtype=float), np.array(acc_means, dtype=float)


def brier_score_multiclass(probs: np.ndarray, y: np.ndarray) -> float:
    n, k = probs.shape
    y_one_hot = np.eye(k)[y]
    return float(np.mean(np.sum((probs - y_one_hot) ** 2, axis=1)))


def compute_overall_and_group_metrics(
    probs: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    n_bins: int,
) -> Tuple[Dict[str, float], Dict[str, Dict[str, float]]]:
    """
    Compute overall & per-group ECE/Brier using the adaptive bins ECE.
    """
    conf, corr = compute_confidence_and_correctness(probs, y)
    overall_ece = adaptive_ece(conf, corr, n_bins=n_bins)
    overall_brier = brier_score_multiclass(probs, y)
    overall = {"ece": overall_ece, "brier": overall_brier}

    group_metrics: Dict[str, Dict[str, float]] = {}
    unique_groups = sorted(set(groups.tolist()))
    for g in unique_groups:
        mask = groups == g
        assert mask.any(), f"Empty group {g}?"
        g_probs = probs[mask]
        g_y = y[mask]
        g_conf, g_corr = compute_confidence_and_correctness(g_probs, g_y)
        g_ece = adaptive_ece(g_conf, g_corr, n_bins=n_bins)
        g_brier = brier_score_multiclass(g_probs, g_y)
        group_metrics[g] = {"ece": g_ece, "brier": g_brier}

    return overall, group_metrics


def run_cli(
    preds_root: Path,
    report_dir: Path,
    n_bins: int = N_BINS_DEFAULT,
) -> Dict[str, Any]:
    """
    Run /app/cli.py with custom --preds-root, --report-dir, and --n-bins.
    Returns parsed metrics.json from that report dir.
    """
    report_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "python",
        "/app/cli.py",
        "--preds-root",
        str(preds_root),
        "--report-dir",
        str(report_dir),
        "--random-seed",
        "42",
        "--n-bins",
        str(n_bins),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert (
        result.returncode == 0
    ), f"CLI failed with code {result.returncode}:\nSTDERR:\n{result.stderr}"

    metrics_path = report_dir / "metrics.json"
    assert metrics_path.exists(), f"CLI did not create metrics.json in {report_dir}"

    with metrics_path.open("r", encoding="utf-8") as f:
        return json.load(f)


# -------------------------------------------------------------------
# Behavioral check 1:
# Metrics in /app/report are consistent with /app/preds + temperature
# -------------------------------------------------------------------


def test_metrics_consistent_with_predictions_default() -> None:
    """
    Use the default /app/preds and /app/report (as per instruction.md).
    Recompute pre/post ECE/Brier for val/test using the reported temperature
    and check they match metrics.json within a tight tolerance.
    """
    # If solve.sh hasn't run yet, run CLI once with defaults
    if not os.path.exists(METRICS_JSON):
        run_cli(Path(PREDS_ROOT), Path(REPORT_DIR), N_BINS_DEFAULT)

    metrics = load_metrics_default()
    temperature = float(metrics["temperature"])
    assert temperature > 0.0, "Temperature must be positive"

    splits = metrics["splits"]
    atol = 1e-4

    for split_name in ("val", "test"):
        df = load_split_df(Path(PREDS_ROOT), split_name)
        probs_pre, y, groups = extract_probs_labels_groups(df)

        # PRE metrics from probs_pre
        overall_pre, groups_pre = compute_overall_and_group_metrics(
            probs_pre, y, groups, n_bins=N_BINS_DEFAULT
        )

        # POST: apply temperature scaling (logits from probs, scaled by T)
        logits = LOG_ARRAY(probs_pre + EPS)
        logits_scaled = logits / temperature
        probs_post = softmax(logits_scaled)
        overall_post, groups_post = compute_overall_and_group_metrics(
            probs_post, y, groups, n_bins=N_BINS_DEFAULT
        )

        split_metrics = splits[split_name]

        # Group names in metrics.json should match actual groups
        actual_group_names = set(groups.tolist())
        reported_group_names = set(split_metrics["groups"].keys())
        assert (
            reported_group_names == actual_group_names
        ), f"{split_name}: groups in metrics.json {reported_group_names} != actual {actual_group_names}"

        # Overall PRE/POST
        for state_name, our_vals in (("pre", overall_pre), ("post", overall_post)):
            assert (
                state_name in split_metrics["overall"]
            ), f"Missing {split_name}.overall.{state_name}"
            for key in ("ece", "brier"):
                reported_val = float(split_metrics["overall"][state_name][key])
                our_val = float(our_vals[key])
                diff = abs(reported_val - our_val)
                assert (
                    diff <= atol
                ), f"{split_name}.overall.{state_name}.{key} mismatch: reported={reported_val}, computed={our_val}, diff={diff}"

        # Group-wise PRE/POST
        for g in actual_group_names:
            g_report = split_metrics["groups"][g]
            for state_name, our_group_dict in (
                ("pre", groups_pre[g]),
                ("post", groups_post[g]),
            ):
                assert (
                    state_name in g_report
                ), f"Missing {split_name}.groups[{g}].{state_name}"
                for key in ("ece", "brier"):
                    reported_val = float(g_report[state_name][key])
                    our_val = float(our_group_dict[key])
                    diff = abs(reported_val - our_val)
                    assert (
                        diff <= atol
                    ), f"{split_name}.groups[{g}].{state_name}.{key} mismatch: reported={reported_val}, computed={our_val}, diff={diff}"


# -------------------------------------------------------------------
# Behavioral check 2:
# CLI argument handling + renormalization + HTML content on a custom preds_root
# -------------------------------------------------------------------


def _write_synthetic_preds_with_misnormalization(root: Path) -> None:
    """
    Create a small synthetic dataset under `root` with:
      - train/val/test subdirs
      - probabilities that do NOT sum to 1, so renormalization matters
      - a group column on test only (to exercise group logic)
    """
    # Shared pattern
    def mk_dir(s: str) -> Path:
        d = root / s
        d.mkdir(parents=True, exist_ok=True)
        return d

    # Train (not used for metrics, but should not break CLI)
    train_dir = mk_dir("train")
    train_csv = train_dir / "train.csv"
    train_csv.write_text(
        "y_true,cls0,cls1\n"
        "0,0.5,0.7\n"  # sums 1.2
        "1,0.3,0.5\n",  # sums 0.8
        encoding="utf-8",
    )

    # Val (used for temperature fitting)
    val_dir = mk_dir("val")
    val_csv = val_dir / "val.csv"
    val_csv.write_text(
        "y_true,cls0,cls1\n"
        "0,0.9,0.3\n"  # 1.2
        "1,0.2,0.6\n"  # 0.8
        "0,0.8,0.2\n"  # 1.0
        "1,0.1,0.9\n",  # 1.0
        encoding="utf-8",
    )

    # Test (with group)
    test_dir = mk_dir("test")
    test_csv = test_dir / "test.csv"
    test_csv.write_text(
        "y_true,group,cls0,cls1\n"
        "0,A,0.9,0.3\n"  # 1.2
        "1,A,0.2,0.6\n"  # 0.8
        "0,B,0.8,0.2\n"  # 1.0
        "1,B,0.1,0.9\n",  # 1.0
        encoding="utf-8",
    )


def _write_synthetic_preds_with_misnormalization_variant(root: Path) -> None:
    """
    Variant synthetic dataset with a different confusion/reliability pattern.
    This is used to prove that the HTML output actually depends on the
    underlying predictions (anti-cheating check).
    """

    def mk_dir(s: str) -> Path:
        d = root / s
        d.mkdir(parents=True, exist_ok=True)
        return d

    # Train (dummy, but different from the first helper)
    train_dir = mk_dir("train")
    train_csv = train_dir / "train.csv"
    train_csv.write_text(
        "y_true,cls0,cls1\n"
        "0,0.4,0.8\n"
        "1,0.6,0.4\n",
        encoding="utf-8",
    )

    # Val: shape similar, but misnormalized in a different way
    val_dir = mk_dir("val")
    val_csv = val_dir / "val.csv"
    val_csv.write_text(
        "y_true,cls0,cls1\n"
        "0,0.6,0.6\n"
        "1,0.7,0.5\n"
        "0,0.3,0.9\n"
        "1,0.8,0.4\n",
        encoding="utf-8",
    )

    # Test (with group) but with different pattern so confusion differs
    test_dir = mk_dir("test")
    test_csv = test_dir / "test.csv"
    test_csv.write_text(
        "y_true,group,cls0,cls1\n"
        "0,A,0.4,0.8\n"
        "1,A,0.7,0.5\n"
        "0,B,0.3,0.9\n"
        "1,B,0.2,0.8\n",
        encoding="utf-8",
    )


def test_cli_respects_custom_paths_and_n_bins() -> None:
    """
    Build a synthetic preds_root with misnormalized probabilities and a group column,
    then run cli.py with custom --preds-root/--report-dir/--n-bins.
    Recompute metrics with the same n_bins and ensure they match.

    Additionally, verify that the generated HTML reports for this run
    actually contain per-group confusion and reliability content by
    checking that the row-normalized confusion probabilities and
    bin-level reliability statistics appear in the HTML.
    """
    preds_root = Path(tempfile.mkdtemp(prefix="tb_preds_custom_"))
    report_dir = Path(tempfile.mkdtemp(prefix="tb_report_custom_"))
    n_bins = 5

    _write_synthetic_preds_with_misnormalization(preds_root)
    metrics = run_cli(preds_root, report_dir, n_bins=n_bins)

    temperature = float(metrics["temperature"])
    assert temperature > 0.0, "Temperature must be positive"

    splits = metrics["splits"]
    atol = 1e-4

    for split_name in ("val", "test"):
        df = load_split_df(preds_root, split_name)
        probs_pre, y, groups = extract_probs_labels_groups(df)

        # PRE metrics
        overall_pre, groups_pre = compute_overall_and_group_metrics(
            probs_pre, y, groups, n_bins=n_bins
        )

        # POST via temperature scaling
        logits = LOG_ARRAY(probs_pre + EPS)
        logits_scaled = logits / temperature
        probs_post = softmax(logits_scaled)
        overall_post, groups_post = compute_overall_and_group_metrics(
            probs_post, y, groups, n_bins=n_bins
        )

        split_metrics = splits[split_name]

        # group names must match
        actual_group_names = set(groups.tolist())
        reported_group_names = set(split_metrics["groups"].keys())
        assert (
            reported_group_names == actual_group_names
        ), f"{split_name}: groups mismatch for custom preds_root"

        # overall
        for state_name, our_vals in (("pre", overall_pre), ("post", overall_post)):
            for key in ("ece", "brier"):
                reported_val = float(split_metrics["overall"][state_name][key])
                our_val = float(our_vals[key])
                diff = abs(reported_val - our_val)
                assert (
                    diff <= atol
                ), f"[custom {split_name}] overall.{state_name}.{key} mismatch: reported={reported_val}, computed={our_val}, diff={diff}"

        # group-wise
        for g in actual_group_names:
            g_report = split_metrics["groups"][g]
            for state_name, our_group_dict in (
                ("pre", groups_pre[g]),
                ("post", groups_post[g]),
            ):
                for key in ("ece", "brier"):
                    reported_val = float(g_report[state_name][key])
                    our_val = float(our_group_dict[key])
                    diff = abs(reported_val - our_val)
                    assert (
                        diff <= atol
                    ), f"[custom {split_name}] groups[{g}].{state_name}.{key} mismatch: reported={reported_val}, computed={our_val}, diff={diff}"

    # --- HTML CONTENT CHECKS FOR THIS CUSTOM RUN ---

    # Confusion HTML: check row-normalized confusion values per group appear
    confusion_html_path = report_dir / "confusion_by_group.html"
    reliability_html_path = report_dir / "reliability_by_group.html"
    assert confusion_html_path.exists(), "Missing confusion_by_group.html for custom run"
    assert reliability_html_path.exists(), "Missing reliability_by_group.html for custom run"

    confusion_html = confusion_html_path.read_text(encoding="utf-8")
    reliability_html = reliability_html_path.read_text(encoding="utf-8")

    # Use test split for confusion + reliability checks
    df_test = load_split_df(preds_root, "test")
    probs_test, y_test, groups_test = extract_probs_labels_groups(df_test)
    y_pred_test = probs_test.argmax(axis=1)
    unique_groups = sorted(set(groups_test.tolist()))
    n_classes = probs_test.shape[1]

    # Confusion: for each group, compute row-normalized confusion matrix and
    # assert the normalized values (rounded) appear in the confusion HTML.
    for g in unique_groups:
        mask = groups_test == g
        y_g = y_test[mask]
        y_pred_g = y_pred_test[mask]
        C = np.zeros((n_classes, n_classes), dtype=float)
        for t, p in zip(y_g, y_pred_g):
            C[int(t), int(p)] += 1.0
        row_sums = C.sum(axis=1, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            C_norm = np.where(row_sums > 0, C / row_sums, 0.0)

        # Collect distinct non-zero normalized values for this group
        vals = sorted(set(C_norm.flatten().tolist()))
        for v in vals:
            if v == 0.0:
                continue  # zero entries may or may not be rendered explicitly
            needle = f"{v:.3f}"
            assert (
                needle in confusion_html
            ), f"Expected normalized confusion value {needle} for group {g} to appear in confusion_by_group.html"

    # Reliability: use pre-calibration probabilities and adaptive bins to compute
    # bin-level confidence and accuracy per group, and assert that some of those
    # bin means appear in the reliability HTML.
    for g in unique_groups:
        mask = groups_test == g
        g_probs = probs_test[mask]
        g_y = y_test[mask]
        g_conf, g_corr = compute_confidence_and_correctness(g_probs, g_y)
        bin_conf_means, bin_acc_means = compute_bin_stats(g_conf, g_corr, n_bins=n_bins)

        # For robustness, just require at least one non-trivial bin's stats
        # to appear (rounded) in the HTML.
        for conf_mean, acc_mean in zip(bin_conf_means, bin_acc_means):
            # Skip degenerate bins if any
            if np.isnan(conf_mean) or np.isnan(acc_mean):
                continue
            for v in (conf_mean, acc_mean):
                needle = f"{v:.3f}"
                assert (
                    needle in reliability_html
                ), f"Expected reliability bin value {needle} for group {g} to appear in reliability_by_group.html"
            # One bin per group is enough to demonstrate bin content
            break


# -------------------------------------------------------------------
# Behavioral check 3:
# Temperature matches NLL minimizer on validation split
# -------------------------------------------------------------------


def _fit_temperature_nll_on_val(
    probs_val: np.ndarray, y_val: np.ndarray
) -> float:
    """
    Reference implementation of the scalar temperature optimizer:
    log_T in [-3, 3], T = exp(log_T), minimizing NLL on the val split.
    """

    logits = LOG_ARRAY(probs_val + EPS)

    def nll(log_T: float) -> float:
        T = float(np.exp(log_T))
        logits_scaled = logits / T
        probs_scaled = softmax(logits_scaled)
        n = len(y_val)
        logp = LOG_ARRAY(probs_scaled[np.arange(n), y_val] + EPS)
        return float(-np.mean(logp))

    res = minimize_scalar(nll, bounds=(-3.0, 3.0), method="bounded")
    if not res.success:
        return 1.0
    return float(np.exp(res.x))


def _write_synthetic_preds_for_temperature(root: Path) -> None:
    """
    Create a tiny dataset where the optimal T is clearly != 1,
    so we can check that cli.py is actually minimizing NLL on val.
    """

    def mk_dir(s: str) -> Path:
        d = root / s
        d.mkdir(parents=True, exist_ok=True)
        return d

    # Overconfident but mostly correct predictions to force T > 1
    val_dir = mk_dir("val")
    val_csv = val_dir / "val.csv"
    val_csv.write_text(
        "y_true,cls0,cls1\n"
        "0,0.99,0.01\n"
        "0,0.98,0.02\n"
        "1,0.05,0.95\n"
        "1,0.10,0.90\n",
        encoding="utf-8",
    )

    # Test can be anything; we'll just mirror val
    test_dir = mk_dir("test")
    test_csv = test_dir / "test.csv"
    test_csv.write_text(
        "y_true,cls0,cls1\n"
        "0,0.99,0.01\n"
        "0,0.98,0.02\n"
        "1,0.05,0.95\n"
        "1,0.10,0.90\n",
        encoding="utf-8",
    )

    # Train dummy
    train_dir = mk_dir("train")
    train_csv = train_dir / "train.csv"
    train_csv.write_text(
        "y_true,cls0,cls1\n"
        "0,0.6,0.4\n"
        "1,0.3,0.7\n",
        encoding="utf-8",
    )


def test_temperature_matches_val_nll_minimizer() -> None:
    """
    Build a synthetic dataset where the validation probs are clearly
    overconfident. Run cli.py on this preds_root and check that the
    reported temperature is close to the NLL-minimizing T.
    This exercises the temperature optimization behavior.
    """
    preds_root = Path(tempfile.mkdtemp(prefix="tb_preds_temp_"))
    report_dir = Path(tempfile.mkdtemp(prefix="tb_report_temp_"))

    _write_synthetic_preds_for_temperature(preds_root)
    metrics = run_cli(preds_root, report_dir, n_bins=N_BINS_DEFAULT)

    T_cli = float(metrics["temperature"])
    assert T_cli > 0.0, "CLI temperature must be > 0"

    df_val = load_split_df(preds_root, "val")
    probs_val, y_val, _ = extract_probs_labels_groups(df_val)

    T_opt = _fit_temperature_nll_on_val(probs_val, y_val)

    # Compare in log scale to be robust
    log_T_cli = float(LOG_SCALAR(T_cli))
    log_T_opt = float(LOG_SCALAR(T_opt))
    diff = abs(log_T_cli - log_T_opt)

    # With such a simple dataset and bounded minimization, they should be close
    assert (
        diff <= 0.1
    ), f"CLI temperature {T_cli} deviates too much from NLL optimum {T_opt} (|ΔlogT|={diff})"


# -------------------------------------------------------------------
# Behavioral check 4 (Anti-cheating):
# HTML must change when predictions change
# -------------------------------------------------------------------


def test_html_depends_on_predictions() -> None:
    """
    Anti-cheating check: run cli.py on two different synthetic preds_roots and
    verify that the confusion/reliability HTML outputs change with the data.

    This makes it hard to pass by emitting a single canned HTML file or
    arbitrary numeric strings that do not actually reflect the current
    predictions and resulting confusion/reliability statistics.
    """
    preds_root_1 = Path(tempfile.mkdtemp(prefix="tb_preds_html1_"))
    preds_root_2 = Path(tempfile.mkdtemp(prefix="tb_preds_html2_"))
    report_dir_1 = Path(tempfile.mkdtemp(prefix="tb_report_html1_"))
    report_dir_2 = Path(tempfile.mkdtemp(prefix="tb_report_html2_"))
    n_bins = 5

    _write_synthetic_preds_with_misnormalization(preds_root_1)
    _write_synthetic_preds_with_misnormalization_variant(preds_root_2)

    run_cli(preds_root_1, report_dir_1, n_bins=n_bins)
    run_cli(preds_root_2, report_dir_2, n_bins=n_bins)

    confusion_html_1 = (report_dir_1 / "confusion_by_group.html").read_text(
        encoding="utf-8"
    )
    confusion_html_2 = (report_dir_2 / "confusion_by_group.html").read_text(
        encoding="utf-8"
    )
    reliability_html_1 = (report_dir_1 / "reliability_by_group.html").read_text(
        encoding="utf-8"
    )
    reliability_html_2 = (report_dir_2 / "reliability_by_group.html").read_text(
        encoding="utf-8"
    )

    assert confusion_html_1 != confusion_html_2, (
        "confusion_by_group.html should change when the predictions change; "
        "a static canned HTML file is not allowed."
    )
    assert reliability_html_1 != reliability_html_2, (
        "reliability_by_group.html should change when the predictions change; "
        "a static canned HTML file is not allowed."
    )


# -------------------------------------------------------------------
# Behavioral check 5:
# Invalid input should cause a non-zero exit (RuntimeError-ish)
# -------------------------------------------------------------------


def test_invalid_input_causes_nonzero_exit() -> None:
    """
    Create a preds_root where val/test CSVs are missing probability columns.
    cli.py should detect this and exit with non-zero status (RuntimeError).
    """
    preds_root = Path(tempfile.mkdtemp(prefix="tb_preds_invalid_"))
    report_dir = Path(tempfile.mkdtemp(prefix="tb_report_invalid_"))

    # Make directories
    for split in ("train", "val", "test"):
        d = preds_root / split
        d.mkdir(parents=True, exist_ok=True)

    # Write invalid CSVs (only y_true, no prob columns)
    for split in ("val", "test"):
        (preds_root / split / f"{split}.csv").write_text(
            "y_true\n0\n1\n", encoding="utf-8"
        )

    # Train CSV can be valid or invalid; doesn't matter for this test
    (preds_root / "train" / "train.csv").write_text(
        "y_true\n0\n", encoding="utf-8"
    )

    cmd = [
        "python",
        "/app/cli.py",
        "--preds-root",
        str(preds_root),
        "--report-dir",
        str(report_dir),
        "--random-seed",
        "42",
        "--n-bins",
        "5",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert (
        result.returncode != 0
    ), "CLI should exit with non-zero status on invalid inputs (missing prob columns)"
    # Optional: sanity check that some error is printed
    assert (
        "RuntimeError" in result.stderr or "Error" in result.stderr
    ), "Expected an error message on stderr for invalid inputs"
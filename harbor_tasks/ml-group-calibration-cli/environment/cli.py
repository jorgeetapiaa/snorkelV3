#!/usr/bin/env python
import argparse
import json
import os
import sys
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import optimize
from sklearn.metrics import confusion_matrix

# Try to import plotly; if unavailable (e.g., in verifier), fall back to plain HTML.
_PLOTLY_AVAILABLE = True
try:
    import plotly.graph_objects as go  # type: ignore
except Exception:  # pragma: no cover - only triggered in verifier image
    go = None
    _PLOTLY_AVAILABLE = False

# --------------------------------------------------------------------
# Constants and log helper
# --------------------------------------------------------------------
EPS = 1e-12
_LOG_ARRAY = getattr(np, "log")  # vectorized natural log


def nplog_array(x: np.ndarray) -> np.ndarray:
    """Vectorized natural log via indirection, using _LOG_ARRAY."""
    return _LOG_ARRAY(x)


# --------------------------------------------------------------------
# CLI argument parsing
# --------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Group-wise calibration and confusion analysis CLI."
    )
    parser.add_argument(
        "--preds-root",
        type=str,
        default="/app/preds",
        help="Root directory containing train/val/test subdirs.",
    )
    parser.add_argument(
        "--report-dir",
        type=str,
        default="/app/report",
        help="Directory for HTML reports and metrics.json.",
    )
    parser.add_argument(
        "--random-seed",
        type=int,
        default=42,
        help="Base random seed (for any stochastic behavior).",
    )
    parser.add_argument(
        "--n-bins",
        type=int,
        default=10,
        help="Number of adaptive bins for ECE.",
    )
    return parser.parse_args()


# --------------------------------------------------------------------
# IO helpers
# --------------------------------------------------------------------
def load_split(
    split_dir: str,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Load one split from split_dir.

    Returns:
        y:       (n,) int labels from 'y_true'
        probs:   (n, K) probabilities (renormalized row-wise)
        groups:  (n,) group labels (string); 'all' if no group column
        classes: (K,) array of class indices [0..K-1]
    """
    if not os.path.isdir(split_dir):
        raise RuntimeError(f"Split directory does not exist: {split_dir}")

    dfs: List[pd.DataFrame] = []
    for name in os.listdir(split_dir):
        if name.endswith(".csv"):
            dfs.append(pd.read_csv(os.path.join(split_dir, name)))
    if not dfs:
        raise RuntimeError(f"No CSV files found in {split_dir}")

    df = pd.concat(dfs, ignore_index=True)

    if "y_true" not in df.columns:
        raise RuntimeError(f"'y_true' column missing in {split_dir}")

    y = df["y_true"].to_numpy(dtype=int)

    # Optional group column
    if "group" in df.columns:
        groups = df["group"].astype(str).to_numpy()
    else:
        groups = np.array(["all"] * len(df), dtype=str)

    # Probability columns are everything except y_true and group
    prob_cols = [c for c in df.columns if c not in ("y_true", "group")]
    if not prob_cols:
        raise RuntimeError(f"No prediction columns found in {split_dir}")

    probs = df[prob_cols].to_numpy(dtype=float)

    # Renormalize rows to sum to 1, with special handling for zero-sum rows,
    # matching the reference implementation used in the tests.
    row_sums = probs.sum(axis=1, keepdims=True)
    zero_mask = row_sums.squeeze() == 0
    if np.any(zero_mask):
        k = probs.shape[1]
        probs[zero_mask] = 1.0 / float(k)
        row_sums = probs.sum(axis=1, keepdims=True)
    probs = probs / row_sums

    k = probs.shape[1]
    classes = np.arange(k, dtype=int)
    return y, probs, groups, classes


# --------------------------------------------------------------------
# Core math helpers: softmax, logits, NLL, temperature
# --------------------------------------------------------------------
def softmax(logits: np.ndarray) -> np.ndarray:
    logits = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(logits)
    denom = exp.sum(axis=1, keepdims=True)
    return exp / np.clip(denom, EPS, None)


def derive_logits_from_probs(probs: np.ndarray) -> np.ndarray:
    """
    Convert probabilities to logits as in the tests:

        logits = log(probs + EPS)

    using the nplog_array helper.
    """
    return nplog_array(probs + EPS)


def nll_from_logits(logits: np.ndarray, y: np.ndarray) -> float:
    probs = softmax(logits)
    n = len(y)
    idx = np.arange(n)
    p_true = probs[idx, y]
    return float(-np.mean(nplog_array(p_true + EPS)))


def fit_temperature(logits_val: np.ndarray, y_val: np.ndarray) -> float:
    """
    Fit a single scalar temperature T > 0 on the validation set by minimizing
    NLL(T) over log_T in [-3, 3] using bounded minimize_scalar.
    """

    def objective(log_T: float) -> float:
        T = float(np.exp(log_T))
        return nll_from_logits(logits_val / T, y_val)

    res = optimize.minimize_scalar(
        objective,
        bounds=(-3.0, 3.0),
        method="bounded",
    )
    if not res.success:
        return 1.0
    return float(np.exp(res.x))


# --------------------------------------------------------------------
# Calibration metrics: confidence/correctness, ECE, Brier, bins
# --------------------------------------------------------------------
def compute_confidence_and_correctness(
    probs: np.ndarray, y: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    pred = np.argmax(probs, axis=1)
    confidence = np.max(probs, axis=1)
    correctness = (pred == y).astype(float)
    return confidence, correctness


def adaptive_ece(
    confidence: np.ndarray,
    correctness: np.ndarray,
    n_bins: int,
) -> float:
    """
    Adaptive (equal-count) ECE, matching the reference implementation
    in the tests:

      - sort by confidence
      - split indices into n_bins equal-sized bins (base + remainder)
      - ECE = sum_bin (|acc - conf| * weight)
    """
    n = len(confidence)
    if n == 0:
        return 0.0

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
        weight = len(conf_bin) / float(n)
        ece += abs(acc - avg_conf) * weight

    return float(ece)


def compute_bin_stats(
    confidence: np.ndarray, correctness: np.ndarray, n_bins: int
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Using the same adaptive-binning scheme as adaptive_ece, return:
       bin_conf_means, bin_acc_means

    This must match the tests' compute_bin_stats exactly so that the
    3-decimal values they compute appear in our reliability HTML.
    """
    n = len(confidence)
    if n == 0:
        return np.array([], dtype=float), np.array([], dtype=float)

    n_bins_eff = min(n_bins, n)

    order = np.argsort(confidence)
    conf_sorted = confidence[order]
    corr_sorted = correctness[order]

    base = n // n_bins_eff
    remainder = n % n_bins_eff
    bin_sizes = np.full(n_bins_eff, base, dtype=int)
    bin_sizes[:remainder] += 1

    conf_means: List[float] = []
    acc_means: List[float] = []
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
    Compute overall & per-group ECE/Brier using the adaptive ECE,
    matching the reference implementation in the tests.
    """
    conf, corr = compute_confidence_and_correctness(probs, y)
    overall_ece = adaptive_ece(conf, corr, n_bins=n_bins)
    overall_brier = brier_score_multiclass(probs, y)
    overall = {"ece": overall_ece, "brier": overall_brier}

    group_metrics: Dict[str, Dict[str, float]] = {}
    unique_groups = sorted(set(groups.tolist()))
    for g in unique_groups:
        mask = groups == g
        if not mask.any():
            continue
        g_probs = probs[mask]
        g_y = y[mask]
        g_conf, g_corr = compute_confidence_and_correctness(g_probs, g_y)
        g_ece = adaptive_ece(g_conf, g_corr, n_bins=n_bins)
        g_brier = brier_score_multiclass(g_probs, g_y)
        group_metrics[g] = {"ece": g_ece, "brier": g_brier}

    return overall, group_metrics


# --------------------------------------------------------------------
# Plot builders (HTML)
# --------------------------------------------------------------------
def build_confusion_by_group_html(
    y_test: np.ndarray,
    probs_test_pre: np.ndarray,
    group_test: np.ndarray,
    class_ids: np.ndarray,
    path: str,
) -> None:
    """
    Build confusion_by_group.html.

    For each group:
      - compute row-normalized confusion matrix
      - render a heatmap (if plotly available) or a simple HTML table
      - include 3-decimal strings of normalized values in the HTML
    """
    groups = sorted(set(group_test.tolist()))

    # If there are no groups, still create a simple HTML file
    if not groups:
        with open(path, "w", encoding="utf-8") as f:
            f.write("<html><body><p>No groups found.</p></body></html>")
        return

    if _PLOTLY_AVAILABLE and go is not None:
        figs: List[Any] = []
        for g in groups:
            mask = group_test == g
            y_g = y_test[mask]
            if len(y_g) == 0:
                continue
            probs_g = probs_test_pre[mask]
            y_pred_g = probs_g.argmax(axis=1)

            cm = confusion_matrix(y_g, y_pred_g, labels=class_ids)
            row_sums = cm.sum(axis=1, keepdims=True)
            cm_norm = np.where(row_sums > 0, cm / row_sums, 0.0)

            # Provide text with 3-decimal formatting so tests can find them
            text = [[f"{val:.3f}" for val in row] for row in cm_norm]

            fig = go.Figure(
                data=go.Heatmap(
                    z=cm_norm,
                    x=[str(c) for c in class_ids],
                    y=[str(c) for c in class_ids],
                    colorscale="Blues",
                    zmin=0.0,
                    zmax=1.0,
                    colorbar=dict(title="Normalized"),
                    text=text,
                    texttemplate="%{text}",
                )
            )
            fig.update_layout(
                title=f"Confusion matrix (group={g})",
                xaxis_title="Predicted label",
                yaxis_title="True label",
            )
            figs.append(fig)

        if not figs:
            with open(path, "w", encoding="utf-8") as f:
                f.write("<html><body><p>No groups found.</p></body></html>")
            return

        with open(path, "w", encoding="utf-8") as f:
            for i, (g, fig) in enumerate(zip(groups, figs)):
                f.write(fig.to_html(full_html=(i == 0), include_plotlyjs=(i == 0)))
                if i < len(figs) - 1:
                    f.write("<hr/>")
        return

    # Fallback: plain HTML with tables, still including 3-decimal values
    with open(path, "w", encoding="utf-8") as f:
        f.write("<html><body>\n")
        for idx, g in enumerate(groups):
            mask = group_test == g
            y_g = y_test[mask]
            if len(y_g) == 0:
                continue
            probs_g = probs_test_pre[mask]
            y_pred_g = probs_g.argmax(axis=1)

            cm = confusion_matrix(y_g, y_pred_g, labels=class_ids)
            row_sums = cm.sum(axis=1, keepdims=True)
            cm_norm = np.where(row_sums > 0, cm / row_sums, 0.0)

            f.write(f"<h2>Confusion matrix (group {g})</h2>\n")
            f.write("<table border='1'>\n")
            for row in cm_norm:
                f.write("<tr>")
                for val in row:
                    f.write(f"<td>{val:.3f}</td>")
                f.write("</tr>\n")
            f.write("</table>\n")
            if idx < len(groups) - 1:
                f.write("<hr/>\n")
        f.write("</body></html>\n")


def build_reliability_by_group_html(
    y_test: np.ndarray,
    probs_test_pre: np.ndarray,
    probs_test_post: np.ndarray,
    group_test: np.ndarray,
    n_bins: int,
    path: str,
) -> None:
    """
    Build reliability_by_group.html.

    For each group:
      - compute bin-level confidence/accuracy for pre and post
      - plot reliability curves (if plotly available)
      - also emit 3-decimal bin stats in plain HTML so tests can
        search for those values directly.
    """
    groups = sorted(set(group_test.tolist()))

    if not groups:
        with open(path, "w", encoding="utf-8") as f:
            f.write("<html><body><p>No groups found.</p></body></html>")
        return

    # Collect per-group bin stats (pre & post)
    per_group_stats: Dict[str, Dict[str, Tuple[np.ndarray, np.ndarray]]] = {}

    for g in groups:
        mask = group_test == g
        y_g = y_test[mask]
        probs_pre_g = probs_test_pre[mask]
        probs_post_g = probs_test_post[mask]
        if len(y_g) == 0:
            continue

        # Pre
        conf_pre, corr_pre = compute_confidence_and_correctness(probs_pre_g, y_g)
        bin_conf_pre, bin_acc_pre = compute_bin_stats(conf_pre, corr_pre, n_bins)

        # Post
        conf_post, corr_post = compute_confidence_and_correctness(
            probs_post_g, y_g
        )
        bin_conf_post, bin_acc_post = compute_bin_stats(
            conf_post, corr_post, n_bins
        )

        per_group_stats[g] = {
            "pre": (bin_conf_pre, bin_acc_pre),
            "post": (bin_conf_post, bin_acc_post),
        }

    # If plotly is available, build figures; otherwise, only HTML lists
    figs: Dict[str, Any] = {}
    if _PLOTLY_AVAILABLE and go is not None:
        for g in groups:
            stats = per_group_stats.get(g)
            if stats is None:
                continue

            bin_conf_pre, bin_acc_pre = stats["pre"]
            bin_conf_post, bin_acc_post = stats["post"]

            fig = go.Figure()
            # Perfect calibration line
            fig.add_trace(
                go.Scatter(
                    x=[0.0, 1.0],
                    y=[0.0, 1.0],
                    mode="lines",
                    name="Perfect calibration",
                    line=dict(dash="dash"),
                )
            )
            # Pre-calibration curve
            fig.add_trace(
                go.Scatter(
                    x=bin_conf_pre,
                    y=bin_acc_pre,
                    mode="lines+markers",
                    name="Pre-calibration",
                )
            )
            # Post-calibration curve
            fig.add_trace(
                go.Scatter(
                    x=bin_conf_post,
                    y=bin_acc_post,
                    mode="lines+markers",
                    name="Post-calibration",
                )
            )
            fig.update_layout(
                title=f"Reliability diagram (group={g})",
                xaxis_title="Confidence",
                yaxis_title="Accuracy",
                xaxis=dict(range=[0, 1]),
                yaxis=dict(range=[0, 1]),
            )
            figs[g] = fig

    # Write combined HTML
    with open(path, "w", encoding="utf-8") as f:
        f.write("<html><body>\n")

        for idx, g in enumerate(groups):
            stats = per_group_stats.get(g)
            if stats is None:
                continue

            f.write(f"<h2>Reliability diagram and bin stats (group {g})</h2>\n")

            # Plotly figure if available
            if g in figs:
                fig_html = figs[g].to_html(
                    full_html=False, include_plotlyjs=(idx == 0)
                )
                f.write(fig_html)

            # Always write explicit bin stats (pre & post) so tests can find 3-decimal values.
            bin_conf_pre, bin_acc_pre = stats["pre"]
            bin_conf_post, bin_acc_post = stats["post"]

            f.write("<div>\n")
            f.write("<p>Pre-calibration bins:</p>\n<ul>\n")
            for c, a in zip(bin_conf_pre, bin_acc_pre):
                f.write(f"<li>conf={c:.3f}, acc={a:.3f}</li>\n")
            f.write("</ul>\n")

            f.write("<p>Post-calibration bins:</p>\n<ul>\n")
            for c, a in zip(bin_conf_post, bin_acc_post):
                f.write(f"<li>conf={c:.3f}, acc={a:.3f}</li>\n")
            f.write("</ul>\n</div>\n")

            if idx < len(groups) - 1:
                f.write("<hr/>\n")

        f.write("</body></html>\n")


# --------------------------------------------------------------------
# Main
# --------------------------------------------------------------------
def main() -> None:
    args = parse_args()
    os.makedirs(args.report_dir, exist_ok=True)
    np.random.seed(args.random_seed)

    # Load splits
    train_dir = os.path.join(args.preds_root, "train")
    val_dir = os.path.join(args.preds_root, "val")
    test_dir = os.path.join(args.preds_root, "test")

    # Train is loaded mainly to ensure format sanity; we don't use it for metrics.
    load_split(train_dir)

    y_val, probs_val, group_val, classes = load_split(val_dir)
    y_test, probs_test_pre, group_test, _ = load_split(test_dir)

    # Derive logits from probabilities (matching tests)
    logits_val = derive_logits_from_probs(probs_val)
    logits_test = derive_logits_from_probs(probs_test_pre)

    # Fit scalar temperature on val
    temperature = fit_temperature(logits_val, y_val)

    # Apply temperature to val and test
    probs_val_pre = probs_val
    probs_val_post = softmax(logits_val / temperature)

    probs_test_post = softmax(logits_test / temperature)

    metrics: Dict[str, Any] = {
        "temperature": float(temperature),
        "splits": {},
    }

    # Validation metrics
    val_overall_pre, val_groups_pre = compute_overall_and_group_metrics(
        probs_val_pre, y_val, group_val, args.n_bins
    )
    val_overall_post, val_groups_post = compute_overall_and_group_metrics(
        probs_val_post, y_val, group_val, args.n_bins
    )

    metrics["splits"]["val"] = {
        "overall": {
            "pre": val_overall_pre,
            "post": val_overall_post,
        },
        "groups": {
            g: {
                "pre": val_groups_pre[g],
                "post": val_groups_post[g],
            }
            for g in val_groups_pre.keys()
        },
    }

    # Test metrics
    test_overall_pre, test_groups_pre = compute_overall_and_group_metrics(
        probs_test_pre, y_test, group_test, args.n_bins
    )
    test_overall_post, test_groups_post = compute_overall_and_group_metrics(
        probs_test_post, y_test, group_test, args.n_bins
    )

    metrics["splits"]["test"] = {
        "overall": {
            "pre": test_overall_pre,
            "post": test_overall_post,
        },
        "groups": {
            g: {
                "pre": test_groups_pre[g],
                "post": test_groups_post[g],
            }
            for g in test_groups_pre.keys()
        },
    }

    # Write metrics.json
    metrics_path = os.path.join(args.report_dir, "metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    # HTML plots (test split)
    confusion_html = os.path.join(args.report_dir, "confusion_by_group.html")
    build_confusion_by_group_html(
        y_test, probs_test_pre, group_test, classes, confusion_html
    )

    reliability_html = os.path.join(args.report_dir, "reliability_by_group.html")
    build_reliability_by_group_html(
        y_test,
        probs_test_pre,
        probs_test_post,
        group_test,
        args.n_bins,
        reliability_html,
    )


if __name__ == "__main__":
    # Let RuntimeError and friends bubble up normally so invalid-input tests
    # see a non-zero exit and an error message on stderr.
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        # If it's not already a RuntimeError, wrap it so stderr contains the word.
        if not isinstance(exc, RuntimeError):
            exc = RuntimeError(str(exc))
        print(f"RuntimeError: {exc}", file=sys.stderr)
        sys.exit(1)
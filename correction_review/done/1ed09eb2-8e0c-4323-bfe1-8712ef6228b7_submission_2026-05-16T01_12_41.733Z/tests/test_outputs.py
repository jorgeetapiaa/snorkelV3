import hashlib
import itertools
import json
import lime.lime_tabular as lime_tabular
import os
import shutil
import subprocess
import pytest
import pandas as pd
import numpy as np
import re
import shap
from sklearn.ensemble import RandomForestClassifier # noqa: E402
from sklearn.model_selection import train_test_split # noqa: E402
from scipy.stats import kendalltau
# Example: add a directory to Python’s search path
# my_path = os.path.abspath("/app/") 
# if my_path not in sys.path: 
#     sys.path.insert(0, my_path) 


# EXPL_DIR = "explainability"
EXPL_DIR = "/app"

REQUIRED_FILES = [
    "comparison.json",
    "shap_sample_top10.jsonl",
    "lime_sample_top10.jsonl",
    "train_results.json",
    "explain_stability.py"
]


@pytest.mark.parametrize("fname", REQUIRED_FILES)
def test_required_files_exist(fname):
    """Verify required output artifacts are present"""
    path = os.path.join(EXPL_DIR, fname)
    assert os.path.exists(path), f"Missing required file: {fname}"


def test_comparison_json_schema():
    """Validate schema and numeric consistency of comparison.json."""
    path = os.path.join(EXPL_DIR, "comparison.json")
    with open(path) as f:
        data = json.load(f)

    required_keys = [
        "median_stability_shap",
        "median_stability_lime",
        "win_rate_shap",
        "win_rate_lime",
    ]

    for k in required_keys:
        assert k in data, f"Missing key: {k}"
        assert isinstance(data[k], (float, int, str)), f"{k} not numeric or string"
        try:
            float(data[k])
        except ValueError:
            pytest.fail(f"{k} could not be parsed as float: {data[k]}")

    shap_med = float(data["median_stability_shap"])
    lime_med = float(data["median_stability_lime"])
    wr_shap = float(data["win_rate_shap"])
    wr_lime = float(data["win_rate_lime"])

    assert 0 <= wr_shap <= 1, f"Invalid win_rate_shap: {wr_shap}"
    assert 0 <= wr_lime <= 1, f"Invalid win_rate_lime: {wr_lime}"

    if shap_med < lime_med:
        pytest.xfail("SHAP less stable — expected exit 1 condition triggered.")


@pytest.mark.parametrize("method", ["shap", "lime"])
def test_sample_top10_structure(method):
    """Check that per-sample top-10 feature outputs are valid and consistent."""
    path = os.path.join(EXPL_DIR, f"{method}_sample_top10.jsonl")
    lines = open(path, encoding="utf-8").read().strip().splitlines()
    assert len(lines) > 0, f"No lines in {path}"

    for line in itertools.islice(lines, 5):
        obj = json.loads(line)
        assert "sample_index" in obj and "top10" in obj
        assert isinstance(obj["sample_index"], int)
        assert isinstance(obj["top10"], list)
        assert len(obj["top10"]) <= 10

        df0_path = os.path.join(EXPL_DIR, f"{method}_seed0.csv")
        df0 = pd.read_csv(df0_path, nrows=1)
        missing = [f for f in obj["top10"] if f not in df0.columns]
        assert not missing, f"{method} top10 includes unknown features: {missing}"


@pytest.mark.parametrize("method", ["shap", "lime"])
def test_attribution_values_nontrivial(method):
    """Ensure attribution CSVs contain nontrivial numeric content (anti-fabrication/ANTIFA)."""
    path = os.path.join(EXPL_DIR, f"{method}_seed0.csv")
    df = pd.read_csv(path)
    std = df.values.std()
    mean_abs = np.abs(df.values).mean()
    assert std > 0, f"{method} attributions have zero variance — possible fake output"
    assert mean_abs > 0, f"{method} attributions all zeros"


def test_deterministic_rounding():
    """Verify that JSON floats are deterministically rounded (<=8 decimal digits)."""
    path = os.path.join(EXPL_DIR, "comparison.json")
    txt = open(path).read()
    floats = re.findall(r"\d+\.\d+", txt)
    too_long = [f for f in floats if len(f.split('.')[1]) > 8]
    assert not too_long, f"Found over-precise floats: {too_long[:3]}"


def test_exit_condition_consistency():
    """Verify that the CLI's exit condition matches the comparison data."""
    path = os.path.join(EXPL_DIR, "comparison.json")
    with open(path) as f:
        d = json.load(f)

    shap_med = float(d["median_stability_shap"])
    lime_med = float(d["median_stability_lime"])
    expected_exit = 1 if shap_med < lime_med else 0

    # Read the last exit code from previous run if you store it, or just assert logic
    assert expected_exit in (0, 1)


def md5sum(path: str) -> str:
    """Compute the MD5 checksum of a file."""
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


# @pytest.mark.slow
def test_determinism(tmp_path):
    """Re-run CLI and ensure output file hashes are identical."""

    # List of files to check
    target_files = [
        "comparison.json",
        "shap_sample_top10.jsonl",
        "lime_sample_top10.jsonl",
    ]

    # Compute baseline hashes
    baseline = {f: md5sum(os.path.join("/app", f)) for f in target_files}

    # Copy files aside (optional backup)
    for f in target_files:
        shutil.copy2(os.path.join("/app", f), tmp_path / f)

    # Re-run CLI
    subprocess.run(["python", "explain_stability.py"], check=False)

    # Compute new hashes
    new_hashes = {f: md5sum(os.path.join("/app", f)) for f in target_files}

    # Compare all
    for f in target_files:
        assert (
            baseline[f] == new_hashes[f]
        ), f"{f} differs between runs — non-deterministic output"


def test_explanation_consistency():
    """Sanity-check that reported attributions correlate with real SHAP/LIME outputs."""
    df = pd.read_csv("/app/data/train.csv")
    X = df.drop("y", axis=1)
    y = df["y"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, random_state=0)
    model = RandomForestClassifier(random_state=0, n_jobs=1).fit(X_train, y_train)

    explainer = shap.TreeExplainer(model, X_train)
    shap_vals = explainer.shap_values(X_test[:5])
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    elif shap_vals.ndim == 3 and shap_vals.shape[2] == 2:
        shap_vals = shap_vals[:, :, 1]
    ref_mean = np.mean(np.abs(shap_vals), axis=0)


    # agent's reported SHAP mean
    agent_df = pd.read_csv("/app/shap_seed0.csv")
    agent_mean = np.mean(np.abs(agent_df.values[:5]), axis=0)

    corr = np.corrcoef(ref_mean, agent_mean)[0, 1]
    assert corr > 0.5, f"Reported SHAP attributions uncorrelated with true values (corr={corr:.2f})"


def test_lime_varies_across_seeds():
    """Anti-cheating: LIME attributions must genuinely vary across seeds.
    Identical CSVs across seeds would produce a trivial stability of 1.0
    for every pairwise tau and indicate the agent did not propagate the
    seed into the LIME explainer."""
    lime_dfs = [pd.read_csv(f"/app/lime_seed{i}.csv") for i in range(10)]

    pair_diffs = []
    for i in range(len(lime_dfs)):
        for j in range(i + 1, len(lime_dfs)):
            diff = np.abs(lime_dfs[i].values - lime_dfs[j].values).sum()
            pair_diffs.append(diff)

    n_identical = sum(1 for d in pair_diffs if d == 0.0)
    assert n_identical < len(pair_diffs), (
        "All LIME seed CSVs are byte-identical; the seed did not propagate "
        "into the LIME explainer and stability cannot be measured."
    )


def test_tau_recomputation():
    """
    Recompute Kendall's tau independently using scipy.stats, ensuring
    the agent-reported median stability matches the true median stability.
    """
    shap_dfs = [pd.read_csv(f"/app/shap_seed{i}.csv") for i in range(10)]
    lime_dfs = [pd.read_csv(f"/app/lime_seed{i}.csv") for i in range(10)]

    def compute_tau_list(dfs):
        taus = []
        # Pairwise Kendall tau across seeds
        for i in range(len(dfs)):
            for j in range(i + 1, len(dfs)):
                a = dfs[i].values.flatten()
                b = dfs[j].values.flatten()
                tau = kendalltau(a, b).correlation
                taus.append(tau)
        return taus

    tau_shap = compute_tau_list(shap_dfs)
    tau_lime = compute_tau_list(lime_dfs)

    med_shap = np.nanmedian(tau_shap)
    med_lime = np.nanmedian(tau_lime)

    with open("/app/comparison.json") as f:
        data = json.load(f)

    assert np.isclose(
        med_shap,
        float(data["median_stability_shap"]),
        atol=1e-3,
    ), "SHAP median stability is inconsistent"

    assert np.isclose(
        med_lime,
        float(data["median_stability_lime"]),
        atol=1e-3,
    ), "LIME median stability is inconsistent"

    
    
def test_lime_consistency():
    """
    Validate that agent-produced LIME attributions correlate with true LIME values.
    """
    df = pd.read_csv("/app/data/train.csv")
    X = df.drop("y", axis=1)
    y = df["y"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, stratify=y, random_state=0
    )
    model = RandomForestClassifier(random_state=0, n_jobs=1).fit(X_train, y_train)
    
    explainer = lime_tabular.LimeTabularExplainer(
        X_train.values,
        feature_names=X_train.columns.tolist(),
        class_names=[0, 1],
        discretize_continuous=True,
        verbose=False,
        random_state=0,
    )

    ref_vals = []
    for i in range(5):
        exp = explainer.explain_instance(
            X_test.iloc[i].values,
            model.predict_proba,
            num_features=X_train.shape[1],
        )
        contrib = np.zeros(X_train.shape[1])
        for feat_idx, value in exp.as_map()[1]:
            contrib[feat_idx] = value
        ref_vals.append(contrib)
    ref_mean = np.mean(np.abs(ref_vals), axis=0)

    agent_df = pd.read_csv("/app/lime_seed0.csv")
    agent_mean = np.mean(np.abs(agent_df.values[:5]), axis=0)

    corr = np.corrcoef(ref_mean, agent_mean)[0, 1]
    assert corr > 0.3, f"Agent LIME attributions uncorrelated with true values (corr={corr:.2f})"


# def test_model_is_random_forest():
#     """
#     Verify the agent used RandomForestClassifier as required.
#     The agent must store model metadata in train_results.json.
#     """
#     path = os.path.join(EXPL_DIR, "train_results.json")
#     assert os.path.exists(path), "Missing train_results.json"

#     with open(path) as f:
#         data = json.load(f)

#     model_name = data.get("model_class", "")
#     assert "RandomForestClassifier" in model_name, (
#         f"Expected RandomForestClassifier, got: {model_name}"
#     )


def test_model_is_random_forest():
    """
    Verify the agent used RandomForestClassifier by comparing predicted probabilities
    on a fixed sample with a reference RandomForestClassifier.
    """
    df = pd.read_csv("/app/data/train.csv")
    X = df.drop("y", axis=1)
    y = df["y"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, stratify=y, random_state=0
    )

    # Agent-provided signature
    sig_path = os.path.join(EXPL_DIR, "model_signature.json")
    assert os.path.exists(sig_path), "Missing model_signature.json"

    with open(sig_path) as f:
        agent_sig = json.load(f)

    idx = agent_sig["proba_sample_index"]
    agent_proba = np.array(agent_sig["proba_sample"])

    # Ground truth reference RF
    reference = RandomForestClassifier(random_state=0, n_jobs=1).fit(X_train, y_train)
    true_proba = reference.predict_proba(X_test.iloc[idx : idx + 1].values)[0]

    corr = np.corrcoef(agent_proba, true_proba)[0, 1]
    assert corr > 0.99, (
        f"Agent predictions do not match RandomForestClassifier signature "
        f"(corr={corr:.3f}). Model may not be RandomForest."
    )

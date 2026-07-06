"""Verifier tests for differential-privacy-budget-allocation-optimizer."""

from __future__ import annotations

import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from allocation_oracle import reference_allocation_report, row_for_query

APP = Path("/app")
BIN = APP / "build" / "dpalloc"
DATA = APP / "data"
STORE = APP / "store"
WORK = Path("/tmp/dpalloc-work")
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SCENARIOS = json.loads((Path(__file__).parent / "scenario_matrix.json").read_text())
SIM_CLOCK = "2025-06-01T00:00:00Z"
GENERATED_AT = "2025-06-01T12:00:00Z"

MANIFESTS = (
    "privacy_budget_registry.json",
    "query_workloads.json",
    "dataset_sensitivity.json",
    "utility_requirements.json",
    "regulatory_policy.json",
    "composition_rules.json",
    "allocation_policy.json",
)

DOC_FILES = ("cli-reference.md",)


def fixture_root() -> Path:
    opt = Path("/opt/verifier-fixtures")
    return opt if opt.is_dir() else FIXTURES


def invoke(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([str(BIN), *args], cwd=str(APP), text=True, capture_output=True, check=False)


def clear_runtime() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True, exist_ok=True)
    if STORE.exists():
        shutil.rmtree(STORE)
    STORE.mkdir(parents=True, exist_ok=True)


def materialize_corpus(folder: str, target: Path) -> Path:
    src = fixture_root() / folder
    assert src.is_dir(), f"fixture missing: {src}"
    target.mkdir(parents=True, exist_ok=True)
    for name in MANIFESTS:
        shutil.copy(src / name, target / name)
    return target


def corpus_dir_for(name: str) -> Path:
    if name == "bundled":
        return DATA
    return materialize_corpus(name, WORK / name)


def run_pipeline(data_dir: Path, out_path: Path, sim_clock: str, generated_at: str) -> dict:
    proc = invoke(["ingest-corpus", "--data", str(data_dir), "--store", str(STORE)])
    assert proc.returncode == 0, proc.stderr
    proc = invoke(
        [
            "optimize-budget",
            "--data",
            str(data_dir),
            "--store",
            str(STORE),
            "--sim-clock",
            sim_clock,
            "--generated-at",
            generated_at,
            "--out",
            str(out_path),
        ]
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(out_path.read_text())


@pytest.fixture(autouse=True)
def _reset_runtime() -> None:
    clear_runtime()


def test_binary_exists():
    assert BIN.is_file()


def test_docs_contract_files_present():
    for name in DOC_FILES:
        assert (APP / "docs" / name).is_file()


def test_ingest_writes_staging_snapshot():
    out = STORE / "allocation_state.json"
    proc = invoke(["ingest-corpus", "--data", str(DATA), "--store", str(STORE)])
    assert proc.returncode == 0, proc.stderr
    snapshot = json.loads(out.read_text())
    assert snapshot["workloads"] == 2
    assert snapshot["query_requirements"] == 4


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_scenario_matrix(scenario: dict):
    data_dir = corpus_dir_for(scenario["corpus"])
    out = WORK / f"{scenario['id']}.json"
    report = run_pipeline(data_dir, out, scenario["sim_clock"], scenario["generated_at"])
    expected = reference_allocation_report(data_dir, scenario["sim_clock"], scenario["generated_at"])
    assert report == expected


def test_export_alias_matches_optimize():
    out_o = WORK / "optimize.json"
    out_e = WORK / "export.json"
    run_pipeline(DATA, out_o, SIM_CLOCK, GENERATED_AT)
    proc = invoke(
        [
            "export-allocation-report",
            "--data",
            str(DATA),
            "--store",
            str(STORE),
            "--sim-clock",
            SIM_CLOCK,
            "--generated-at",
            GENERATED_AT,
            "--out",
            str(out_e),
        ]
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(out_o.read_text()) == json.loads(out_e.read_text())


def test_query_allocations_sorted_by_id():
    report = run_pipeline(DATA, WORK / "sort.json", SIM_CLOCK, GENERATED_AT)
    ids = [row["query_id"] for row in report["query_allocations"]]
    assert ids == sorted(ids)


def test_attestation_hash_matches_canonical_json():
    report = run_pipeline(DATA, WORK / "attest.json", SIM_CLOCK, GENERATED_AT)
    expected = reference_allocation_report(DATA, SIM_CLOCK, GENERATED_AT)
    assert report["attestation"]["witness_hash"] == expected["attestation"]["witness_hash"]


def test_report_deterministic_across_runs():
    first = run_pipeline(DATA, WORK / "run1.json", SIM_CLOCK, GENERATED_AT)
    second = run_pipeline(DATA, WORK / "run2.json", SIM_CLOCK, GENERATED_AT)
    assert first == second


def test_cli_rejects_unknown_command():
    proc = invoke(["not-a-command"])
    assert proc.returncode != 0


def test_cli_requires_optimize_flags():
    proc = invoke(["optimize-budget", "--data", str(DATA), "--store", str(STORE)])
    assert proc.returncode != 0


def test_manifest_order_independent():
    shuffled = WORK / "shuffled"
    shuffled.mkdir(parents=True, exist_ok=True)
    names = list(MANIFESTS)
    random.seed(23)
    random.shuffle(names)
    for name in names:
        shutil.copy(DATA / name, shuffled / name)
    report = run_pipeline(shuffled, WORK / "shuf.json", SIM_CLOCK, GENERATED_AT)
    expected = reference_allocation_report(DATA, SIM_CLOCK, GENERATED_AT)
    assert report == expected


def test_reference_oracle_independent():
    expected = reference_allocation_report(DATA, SIM_CLOCK, GENERATED_AT)
    assert expected["allocation_summary"]["queries_allocated"] == 4


def test_bundled_corpus_files_complete():
    for name in MANIFESTS:
        assert (DATA / name).is_file()


def test_hidden_tight_budget_respects_cap():
    hidden = materialize_corpus("hidden_tight_budget", WORK / "tight")
    report = run_pipeline(hidden, WORK / "tight.json", SIM_CLOCK, GENERATED_AT)
    assert report["allocation_summary"]["total_composed_cost"] <= report["allocation_summary"]["allocatable_budget"]


def test_hidden_high_sensitivity_effective_epsilon():
    hidden = materialize_corpus("hidden_high_sensitivity", WORK / "sens")
    report = run_pipeline(hidden, WORK / "sens.json", SIM_CLOCK, GENERATED_AT)
    row = row_for_query(report, "q_count")
    assert row["effective_epsilon"] > row["epsilon_allocated"]


def test_hidden_parallel_flip_composition():
    hidden = materialize_corpus("hidden_parallel_flip", WORK / "flip")
    report = run_pipeline(hidden, WORK / "flip.json", SIM_CLOCK, GENERATED_AT)
    expected = reference_allocation_report(hidden, SIM_CLOCK, GENERATED_AT)
    assert report["composition_ledger"] == expected["composition_ledger"]


def test_hidden_regulatory_group_compliance():
    hidden = materialize_corpus("hidden_regulatory_group", WORK / "reg")
    report = run_pipeline(hidden, WORK / "reg.json", SIM_CLOCK, GENERATED_AT)
    grp = next(row for row in report["regulatory_checks"] if row["scope_id"] == "grp_par_b")
    assert "compliant" in grp


def test_hidden_single_workload_coverage():
    hidden = materialize_corpus("hidden_single_workload", WORK / "single")
    report = run_pipeline(hidden, WORK / "single.json", SIM_CLOCK, GENERATED_AT)
    assert len(report["query_allocations"]) == 1


def test_hidden_verifier_fixtures_path_used():
    hidden = {s["corpus"] for s in SCENARIOS if s["corpus"] != "bundled"}
    assert "hidden_tight_budget" in hidden
    assert len(hidden) >= 5


def test_bundled_sequential_group_cost():
    report = run_pipeline(DATA, WORK / "seq.json", SIM_CLOCK, GENERATED_AT)
    ledger = next(row for row in report["composition_ledger"] if row["composition_group_id"] == "grp_seq_a")
    assert ledger["composition_mode"] == "sequential"
    assert ledger["composed_epsilon"] == pytest.approx(2.68, abs=0.01)


def test_bundled_reserve_remaining():
    report = run_pipeline(DATA, WORK / "reserve.json", SIM_CLOCK, GENERATED_AT)
    assert report["allocation_summary"]["reserve_remaining"] == 0.5


def test_evidence_sorted_lexicographically():
    report = run_pipeline(DATA, WORK / "evidence.json", SIM_CLOCK, GENERATED_AT)
    for row in report["query_allocations"]:
        assert row["evidence"] == sorted(row["evidence"])

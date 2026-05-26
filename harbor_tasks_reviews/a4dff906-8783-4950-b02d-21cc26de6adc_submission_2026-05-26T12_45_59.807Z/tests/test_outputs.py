from __future__ import annotations

import hashlib
import json
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

TASK_FILE_CANDIDATES = [
    Path("/app/task_file"),
    Path(__file__).resolve().parents[1] / "environment" / "task_file",
]
TASK_FILE = next(path for path in TASK_FILE_CANDIDATES if path.exists())
INP = TASK_FILE / "input_data"
OUT = TASK_FILE / "output_data"
SCRIPTS = TASK_FILE / "scripts"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(SCRIPTS))

from model_for_tests import score_strict  # noqa: E402

MODEL_PY_SHA256 = "73dcae144b6979602d21850ac61f21e94ea4153cba89d5536c4947c870bd6514"

RAW_THRESHOLD = 0.84
STRICT_THRESHOLD = 0.76
PERTURBED_STRICT_FLOOR = 0.50
MIN_ASSIGNED = 145
MIN_WINDOWS = 7
MIN_DISTRICTS = 6
MIN_TANKS = 12
MIN_MODES = 3
MAX_WINDOW_SHARE = 0.24
MAX_DISTRICT_SHARE = 0.24
MIN_DISTINCT_DOSE_PAIRS = 12
MIN_DOSE_STDDEV = 0.55

FLOORS = {
    "coverage_score": 0.88,
    "critical_score": 0.86,
    "quality_score": 0.78,
    "energy_score": 0.55,
    "balance_score": 0.70,
    "mode_shape_score": 0.65,
    "mode_spike_corr": 0.25,
}

REQUIRED_FIELDS = {
    "zone_id",
    "tank_id",
    "pump_id",
    "window",
    "flow_m3",
    "chlorine_dose_mg_l",
    "coagulant_dose_mg_l",
    "priority_rank",
    "treatment_mode",
}

VALID_MODES = {"NORMAL", "BOOST", "BUFFER"}
GO_SOURCE_ROOTS = [Path("/app"), Path("/tmp")]
GO_REQUIRED_TOKENS = ("package main", "os.Args", "os.Open", "json.Unmarshal")
GO_MIN_SLOC = 80


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def read_plan(output_dir: Path = OUT) -> list[dict]:
    return read_jsonl(output_dir / "treatment_plan.jsonl")


def read_summary(output_dir: Path = OUT) -> dict:
    return json.loads((output_dir / "plan_summary.json").read_text())


def load_inputs(input_dir: Path = INP) -> tuple[dict, dict, dict]:
    zones = {row["zone_id"]: row for row in read_jsonl(input_dir / "zones.jsonl")}
    tanks = {row["tank_id"]: row for row in read_jsonl(input_dir / "tanks.jsonl")}
    pumps = {row["pump_id"]: row for row in read_jsonl(input_dir / "pumps.jsonl")}
    return zones, tanks, pumps


def canonical_plan(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda row: row["zone_id"])


def expected_summary(rows: list[dict], zones: dict, pumps: dict) -> dict:
    window_counts = Counter(str(int(row["window"])) for row in rows)
    district_counts = Counter(zones[row["zone_id"]]["district"] for row in rows)
    tank_counts = Counter(row["tank_id"] for row in rows)
    mode_counts = Counter(row["treatment_mode"] for row in rows)
    total_flow = sum(float(row["flow_m3"]) for row in rows)
    total_energy = sum(float(row["flow_m3"]) * float(pumps[row["pump_id"]]["kw_per_m3"]) for row in rows)
    total_chlorine = sum(float(row["chlorine_dose_mg_l"]) * float(row["flow_m3"]) / 1000.0 for row in rows)
    total_coagulant = sum(float(row["coagulant_dose_mg_l"]) * float(row["flow_m3"]) / 1000.0 for row in rows)
    return {
        "assigned_count": len(rows),
        "window_counts": dict(sorted(window_counts.items())),
        "district_counts": dict(sorted(district_counts.items())),
        "tank_counts": dict(sorted(tank_counts.items())),
        "mode_counts": dict(sorted(mode_counts.items())),
        "total_flow_m3": round(total_flow, 6),
        "total_energy_kwh": round(total_energy, 6),
        "total_chlorine_kg": round(total_chlorine, 6),
        "total_coagulant_kg": round(total_coagulant, 6),
    }


def normalize_summary(summary: dict) -> dict:
    normalized = dict(summary)
    for key in ("window_counts", "district_counts", "tank_counts", "mode_counts"):
        normalized[key] = {str(k): int(v) for k, v in summary.get(key, {}).items()}
    for key in ("total_flow_m3", "total_energy_kwh", "total_chlorine_kg", "total_coagulant_kg"):
        normalized[key] = round(float(summary[key]), 6)
    normalized["assigned_count"] = int(summary["assigned_count"])
    return normalized


def go_tool() -> str:
    preferred = Path("/usr/local/go/bin/go")
    if preferred.exists():
        return str(preferred)
    found = shutil.which("go")
    assert found, "Go toolchain not found at /usr/local/go/bin/go or on PATH"
    return found


def build_first_compilable(go_sources: list[Path], build_dir: Path) -> Path:
    errors: list[str] = []
    for source in go_sources:
        target_source = build_dir / source.name
        shutil.copy(source, target_source)
        binary = build_dir / f"{source.stem}_solver"
        result = subprocess.run(
            [go_tool(), "build", "-o", str(binary), str(target_source)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            return binary
        errors.append(f"{source}: {result.stderr[-800:]}")
    pytest.fail("no discovered Go source compiled as a standalone file:\n" + "\n".join(errors))


def run_solver(binary: Path, input_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [str(binary), str(input_dir), str(output_dir)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr[-1500:] or result.stdout[-1500:]
    assert (output_dir / "treatment_plan.jsonl").exists(), "solver did not write treatment_plan.jsonl"
    assert (output_dir / "plan_summary.json").exists(), "solver did not write plan_summary.json"


def rewrite_input_hashes(input_dir: Path) -> None:
    hashes = {}
    for path in sorted(input_dir.iterdir()):
        if path.is_file() and path.name != "input_hashes.json":
            hashes[path.name] = sha256_file(path)
    (input_dir / "input_hashes.json").write_text(json.dumps(hashes, indent=2, sort_keys=True) + "\n")


def make_perturbed_input(source_dir: Path, destination_dir: Path, submitted_plan: list[dict]) -> str:
    shutil.copytree(source_dir, destination_dir)
    assigned = {row["zone_id"] for row in submitted_plan}
    rows = read_jsonl(destination_dir / "zones.jsonl")
    candidates = [row for row in rows if row["zone_id"] not in assigned]
    target = candidates[0] if candidates else rows[0]
    target["mandatory"] = True
    target["criticality"] = 10
    target["spike_risk"] = 99.0
    target["earliest_window"] = 1
    target["latest_window"] = 8
    target["demand_m3"] = round(min(float(target["demand_m3"]), 420.0), 2)
    target["source_chlorine_mg_l"] = min(float(target["source_chlorine_mg_l"]) + 0.04, 0.9)
    with (destination_dir / "zones.jsonl").open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    rewrite_input_hashes(destination_dir)
    return str(target["zone_id"])


@pytest.fixture(scope="module")
def submitted_plan() -> list[dict]:
    return read_plan()


@pytest.fixture(scope="module")
def submitted_summary() -> dict:
    return read_summary()


@pytest.fixture(scope="module")
def go_sources() -> list[Path]:
    found: list[Path] = []
    for root in GO_SOURCE_ROOTS:
        if not root.exists():
            continue
        for path in root.rglob("*.go"):
            parts = set(path.parts)
            if {"tests", "solution", "input_data", "output_data"} & parts:
                continue
            found.append(path)
    unique = sorted(set(found), key=lambda path: str(path))
    assert unique, "no Go source file found under /app or /tmp"
    return unique


@pytest.fixture(scope="module")
def compiled_go(go_sources: list[Path], tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_first_compilable(go_sources, tmp_path_factory.mktemp("go_build"))


class TestInputIntegrity:
    def test_input_hashes_match(self) -> None:
        expected = json.loads((INP / "input_hashes.json").read_text())
        for filename, digest in expected.items():
            path = INP / filename
            assert path.exists(), f"{filename} is missing"
            assert sha256_file(path) == digest, f"{filename} was modified"

    def test_public_model_hash_matches(self) -> None:
        assert sha256_file(SCRIPTS / "model.py") == MODEL_PY_SHA256


class TestOutputExists:
    def test_plan_exists(self) -> None:
        assert (OUT / "treatment_plan.jsonl").exists()
        assert read_plan()

    def test_summary_exists(self) -> None:
        assert (OUT / "plan_summary.json").exists()
        assert isinstance(read_summary(), dict)


class TestSchema:
    def test_required_plan_fields(self, submitted_plan: list[dict]) -> None:
        for row in submitted_plan:
            assert set(row) == REQUIRED_FIELDS

    def test_zone_ids_unique_and_known(self, submitted_plan: list[dict]) -> None:
        zones, tanks, pumps = load_inputs()
        seen = [row["zone_id"] for row in submitted_plan]
        assert len(seen) == len(set(seen))
        assert set(seen).issubset(zones)
        assert {row["tank_id"] for row in submitted_plan}.issubset(tanks)
        assert {row["pump_id"] for row in submitted_plan}.issubset(pumps)

    def test_values_in_basic_ranges(self, submitted_plan: list[dict]) -> None:
        priorities = []
        for row in submitted_plan:
            assert 1 <= int(row["window"]) <= 8
            assert float(row["flow_m3"]) > 0
            assert 0.6 <= float(row["chlorine_dose_mg_l"]) <= 4.8
            assert 0.25 <= float(row["coagulant_dose_mg_l"]) <= 8.0
            assert row["treatment_mode"] in VALID_MODES
            priorities.append(int(row["priority_rank"]))
        assert sorted(priorities) == list(range(1, len(submitted_plan) + 1))


class TestHardConstraints:
    def test_public_model_reports_no_penalty(self) -> None:
        result = score_strict()
        assert not result.get("penalty"), result
        assert not result.get("error"), result

    def test_all_mandatory_assigned(self, submitted_plan: list[dict]) -> None:
        zones, _, _ = load_inputs()
        assigned = {row["zone_id"] for row in submitted_plan}
        missing = [zone_id for zone_id, row in zones.items() if row["mandatory"] and zone_id not in assigned]
        assert not missing


class TestScoreThresholds:
    def test_raw_score_threshold(self) -> None:
        result = score_strict()
        assert result["total_score"] >= RAW_THRESHOLD, result

    def test_strict_score_threshold(self) -> None:
        result = score_strict()
        assert result["total_score_strict"] >= STRICT_THRESHOLD, result

    def test_subscore_floors(self) -> None:
        result = score_strict()
        for key, floor in FLOORS.items():
            assert result[key] >= floor, f"{key} below floor: {result}"


class TestAntiShortcut:
    def test_minimum_assigned(self, submitted_plan: list[dict]) -> None:
        assert len(submitted_plan) >= MIN_ASSIGNED

    def test_uses_multiple_windows_districts_tanks_and_modes(self, submitted_plan: list[dict]) -> None:
        zones, _, _ = load_inputs()
        assert len({int(row["window"]) for row in submitted_plan}) >= MIN_WINDOWS
        assert len({zones[row["zone_id"]]["district"] for row in submitted_plan}) >= MIN_DISTRICTS
        assert len({row["tank_id"] for row in submitted_plan}) >= MIN_TANKS
        assert len({row["treatment_mode"] for row in submitted_plan}) >= MIN_MODES

    def test_no_single_window_or_district_dominates(self, submitted_plan: list[dict]) -> None:
        zones, _, _ = load_inputs()
        n = len(submitted_plan)
        window_counts = Counter(str(int(row["window"])) for row in submitted_plan)
        district_counts = Counter(zones[row["zone_id"]]["district"] for row in submitted_plan)
        assert max(window_counts.values()) / n <= MAX_WINDOW_SHARE
        assert max(district_counts.values()) / n <= MAX_DISTRICT_SHARE

    def test_doses_are_not_placeholder_constants(self, submitted_plan: list[dict]) -> None:
        chlorine = [float(row["chlorine_dose_mg_l"]) for row in submitted_plan]
        coagulant = [float(row["coagulant_dose_mg_l"]) for row in submitted_plan]
        dose_pairs = {(round(c, 1), round(g, 1)) for c, g in zip(chlorine, coagulant, strict=True)}
        assert len(dose_pairs) >= MIN_DISTINCT_DOSE_PAIRS
        assert statistics.pstdev(chlorine) >= MIN_DOSE_STDDEV
        assert statistics.pstdev(coagulant) >= MIN_DOSE_STDDEV

    def test_summary_matches_plan(self, submitted_plan: list[dict], submitted_summary: dict) -> None:
        zones, _, pumps = load_inputs()
        assert normalize_summary(submitted_summary) == expected_summary(submitted_plan, zones, pumps)


class TestGoLanguageRequirement:
    def test_go_source_exists(self, go_sources: list[Path]) -> None:
        substantive = []
        for source in go_sources:
            text = source.read_text(errors="ignore")
            sloc = sum(1 for line in text.splitlines() if line.strip() and not line.strip().startswith("//"))
            if sloc >= GO_MIN_SLOC and all(token in text for token in GO_REQUIRED_TOKENS):
                substantive.append(source)
        assert substantive, "Go source must be a substantive standalone planner, not a stub"

    def test_go_source_compiles(self, compiled_go: Path) -> None:
        assert compiled_go.exists()

    def test_go_binary_reproduces_main_plan(
        self,
        compiled_go: Path,
        submitted_plan: list[dict],
        submitted_summary: dict,
        tmp_path: Path,
    ) -> None:
        fresh_out = tmp_path / "fresh_output"
        run_solver(compiled_go, INP, fresh_out)
        result = score_strict(INP, fresh_out)
        assert not result.get("penalty"), result
        assert result["total_score"] >= RAW_THRESHOLD, result
        assert result["total_score_strict"] >= STRICT_THRESHOLD, result
        assert canonical_plan(read_plan(fresh_out)) == canonical_plan(submitted_plan)
        assert normalize_summary(read_summary(fresh_out)) == normalize_summary(submitted_summary)

    def test_solver_responds_to_perturbed_inputs(
        self,
        compiled_go: Path,
        submitted_plan: list[dict],
        tmp_path: Path,
    ) -> None:
        perturbed_in = tmp_path / "perturbed_input"
        target = make_perturbed_input(INP, perturbed_in, submitted_plan)
        perturbed_out = tmp_path / "perturbed_output"
        run_solver(compiled_go, perturbed_in, perturbed_out)
        new_plan = read_plan(perturbed_out)
        assert canonical_plan(new_plan) != canonical_plan(submitted_plan), "solver did not re-plan after input perturbation"
        assert target in {row["zone_id"] for row in new_plan}, "solver ignored newly mandatory high-priority zone"
        assert len(new_plan) >= MIN_ASSIGNED
        result = score_strict(perturbed_in, perturbed_out)
        assert not result.get("penalty"), result
        assert result["total_score_strict"] >= PERTURBED_STRICT_FLOOR, result

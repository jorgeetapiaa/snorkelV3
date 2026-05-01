"""tests for milestone 3: aggregated drainage adequacy report."""
import json
import os
import subprocess

ALLOWED_RECOMMENDATIONS = {
    "increase_aggregate_thickness",
    "add_weep_holes",
    "upsize_pipe_diameter",
}
WALL_IDS = [f"W{i:03d}" for i in range(1, 31)]


def _load_report() -> dict:
    path = "/app/out/drainage_report.json"
    assert os.path.isfile(path), f"missing {path}"
    with open(path) as f:
        return json.load(f)


class TestMilestone3:
    """milestone 3: drainage-cli report aggregates per-wall outputs into drainage_report.json."""

    def test_report_structure_and_counts(self, derby) -> None:
        """drainage_report.json has adequate_count, inadequate_count, and entries summing to total walls."""
        report = _load_report()
        assert "adequate_count" in report
        assert "inadequate_count" in report
        assert "entries" in report
        entries = report["entries"]
        total = report["adequate_count"] + report["inadequate_count"]
        assert total == len(WALL_IDS), (
            f"adequate_count + inadequate_count = {total}, expected {len(WALL_IDS)}"
        )
        assert len(entries) == len(WALL_IDS)
        # counts must match the is_adequate flags on entries
        ad = sum(1 for e in entries if e["is_adequate"])
        inad = sum(1 for e in entries if not e["is_adequate"])
        assert report["adequate_count"] == ad
        assert report["inadequate_count"] == inad

    def test_report_regenerates_missing_output(self, derby) -> None:
        """drainage-cli report rebuilds drainage_report.json from the current seepage files when the report is missing."""
        report_path = "/app/out/drainage_report.json"
        if os.path.isfile(report_path):
            os.remove(report_path)
        assert not os.path.isfile(report_path), "precondition: report should be absent"
        subprocess.run(
            ["/app/bin/drainage-cli", "report"], check=True, timeout=120
        )
        assert os.path.isfile(report_path), (
            "drainage-cli report did not regenerate drainage_report.json"
        )
        report = _load_report()
        assert len(report["entries"]) == len(WALL_IDS)
        assert report["adequate_count"] + report["inadequate_count"] == len(WALL_IDS)

    def test_entries_match_per_wall_outputs(self, derby) -> None:
        """each entry carries wall_id, is_adequate, benefit_ratio, peak_phreatic_height_m matching seepage_<wall>.json."""
        report = _load_report()
        by_id = {e["wall_id"]: e for e in report["entries"]}
        assert set(by_id) == set(WALL_IDS)
        for wid in WALL_IDS:
            with open(f"/app/out/seepage_{wid}.json") as f:
                src = json.load(f)
            e = by_id[wid]
            for field in ("is_adequate", "benefit_ratio", "peak_phreatic_height_m"):
                assert e[field] == src[field], f"{wid}: {field} differs from source"
            assert "recommendations" in e and isinstance(e["recommendations"], list)

    def test_adequate_walls_have_empty_recommendations(self, derby) -> None:
        """adequate walls carry an empty recommendations list."""
        report = _load_report()
        for e in report["entries"]:
            if e["is_adequate"]:
                assert e["recommendations"] == [], (
                    f"{e['wall_id']}: adequate wall has non-empty recommendations {e['recommendations']}"
                )

    def test_report_consumes_seepage_files(self, derby) -> None:
        """report must derive counts from the live seepage_*.json files — flipping one entry must shift the totals on rerun."""
        baseline = _load_report()
        adequate_ids = [e["wall_id"] for e in baseline["entries"] if e["is_adequate"]]
        assert adequate_ids, "need at least one adequate wall to perform this test"
        target = adequate_ids[0]
        src_path = f"/app/out/seepage_{target}.json"
        with open(src_path) as f:
            original = json.load(f)
        try:
            mutated = dict(original)
            mutated["is_adequate"] = False
            with open(src_path, "w") as f:
                json.dump(mutated, f)
            subprocess.run(
                ["/app/bin/drainage-cli", "report"], check=True, timeout=120
            )
            new_report = _load_report()
            assert new_report["adequate_count"] == baseline["adequate_count"] - 1
            assert new_report["inadequate_count"] == baseline["inadequate_count"] + 1
            target_entry = next(
                e for e in new_report["entries"] if e["wall_id"] == target
            )
            assert target_entry["is_adequate"] is False
            assert target_entry["recommendations"], (
                f"{target}: flipped to inadequate but recommendations remained empty"
            )
        finally:
            with open(src_path, "w") as f:
                json.dump(original, f)
            subprocess.run(
                ["/app/bin/drainage-cli", "report"], check=True, timeout=120
            )

    def test_inadequate_walls_have_valid_recommendations(self, derby) -> None:
        """inadequate walls list at least one recommendation drawn from the allowed set."""
        report = _load_report()
        saw_inadequate = False
        for e in report["entries"]:
            if not e["is_adequate"]:
                saw_inadequate = True
                recs = e["recommendations"]
                assert len(recs) >= 1, f"{e['wall_id']}: inadequate wall has empty recommendations"
                for r in recs:
                    assert r in ALLOWED_RECOMMENDATIONS, (
                        f"{e['wall_id']}: recommendation '{r}' not in allowed set"
                    )
        assert saw_inadequate, "no inadequate walls in report — check dataset severity"

"""tests for milestone 2: per-wall seepage analysis output."""
import json
import math
import os
import subprocess

GAMMA_W = 9.81
G_ACC = 9.81
WALL_IDS = [f"W{i:03d}" for i in range(1, 31)]

REQUIRED_FIELDS = (
    "wall_id",
    "undrained_max_force_kn_per_m",
    "peak_phreatic_height_m",
    "drained_max_force_kn_per_m",
    "drain_capacity_m3_per_s",
    "peak_inflow_m3_per_s",
    "benefit_ratio",
    "is_adequate",
)


def _load(wall_id: str) -> dict:
    path = f"/app/out/seepage_{wall_id}.json"
    assert os.path.isfile(path), f"missing {path}"
    with open(path) as f:
        return json.load(f)


class TestMilestone2:
    """milestone 2: drainage-cli analyze --wall WALL_ID writes seepage_<wall_id>.json."""

    def test_seepage_files_exist_with_required_fields(self, derby) -> None:
        """one seepage_<wall>.json per wall with every required field present."""
        for wid in WALL_IDS:
            data = _load(wid)
            for field in REQUIRED_FIELDS:
                assert field in data, f"{wid}: missing {field}"
            assert data["wall_id"] == wid
            assert isinstance(data["is_adequate"], bool)
            for f in REQUIRED_FIELDS:
                if f not in ("wall_id", "is_adequate"):
                    assert isinstance(data[f], (int, float)), f"{wid}: {f} is not numeric"

    def test_analyze_regenerates_missing_output(self, derby) -> None:
        """drainage-cli analyze rewrites the seepage file from live derby state when the file is missing."""
        wid = "W003"
        out_path = f"/app/out/seepage_{wid}.json"
        if os.path.isfile(out_path):
            os.remove(out_path)
        assert not os.path.isfile(out_path), "precondition: output file should be absent"
        subprocess.run(
            ["/app/bin/drainage-cli", "analyze", "--wall", wid],
            check=True,
            timeout=180,
        )
        assert os.path.isfile(out_path), (
            f"analyze did not regenerate {out_path}"
        )
        data = _load(wid)
        for field in REQUIRED_FIELDS:
            assert field in data, f"regenerated {wid}: missing {field}"

    def test_undrained_force_formula(self, derby) -> None:
        """undrained_max_force_kn_per_m = 0.5 · γ_w · height_m² for every wall."""
        rows = derby.export(
            "SELECT wall_id, height_m FROM walls ORDER BY wall_id", "/tmp/_t_h.csv"
        )
        for wid, h in rows:
            data = _load(wid)
            expected = 0.5 * GAMMA_W * float(h) ** 2
            assert math.isclose(
                data["undrained_max_force_kn_per_m"], expected, rel_tol=1e-6, abs_tol=1e-9
            ), f"{wid}: expected {expected}, got {data['undrained_max_force_kn_per_m']}"

    def test_drained_force_and_benefit_ratio_formulas(self, derby) -> None:
        """drained_max_force = 0.5·γ_w·peak² and benefit_ratio matches its formula."""
        for wid in WALL_IDS:
            data = _load(wid)
            peak = data["peak_phreatic_height_m"]
            assert peak >= 0.0, f"{wid}: peak_phreatic_height_m must be non-negative"
            expected_force = 0.5 * GAMMA_W * peak * peak
            assert math.isclose(
                data["drained_max_force_kn_per_m"],
                expected_force,
                rel_tol=1e-6,
                abs_tol=1e-9,
            ), f"{wid}: drained force inconsistent with peak_phreatic_height_m"
            u = data["undrained_max_force_kn_per_m"]
            d = data["drained_max_force_kn_per_m"]
            expected_benefit = (u - d) / u
            assert math.isclose(
                data["benefit_ratio"], expected_benefit, rel_tol=1e-6, abs_tol=1e-9
            ), f"{wid}: benefit_ratio inconsistent"

    def test_peak_inflow_formula(self, derby) -> None:
        """peak_inflow_m3_per_s = peak intensity (m/s) × backfill_width × wall_length."""
        rows = derby.export(
            "SELECT wall_id, backfill_width_m, wall_length_m FROM walls ORDER BY wall_id",
            "/tmp/_t_geom.csv",
        )
        geom = {r[0]: (float(r[1]), float(r[2])) for r in rows}
        peak_rows = derby.export(
            "SELECT wall_id, MAX(intensity_mm_per_hr) FROM design_storms GROUP BY wall_id",
            "/tmp/_t_peak.csv",
        )
        peak_int = {r[0]: float(r[1]) for r in peak_rows}
        for wid in WALL_IDS:
            bw, wl = geom[wid]
            i_ms = peak_int[wid] / 1000.0 / 3600.0
            expected = i_ms * bw * wl
            data = _load(wid)
            assert math.isclose(
                data["peak_inflow_m3_per_s"], expected, rel_tol=1e-6, abs_tol=1e-12
            ), f"{wid}: peak_inflow expected {expected}, got {data['peak_inflow_m3_per_s']}"

    def test_drain_capacity_formula(self, derby) -> None:
        """drain_capacity_m3_per_s = manning pipe + N_weeps·orifice(peak head) + agg term."""
        rows = derby.export(
            "SELECT w.wall_id, w.wall_length_m, p.diameter_m, p.slope, p.manning_n, "
            "wh.spacing_m, wh.diameter_m, wh.discharge_coeff, "
            "a.thickness_m, a.k_agg_m_per_s "
            "FROM walls w "
            "JOIN pipe_drains p ON w.wall_id=p.wall_id "
            "JOIN weep_holes wh ON w.wall_id=wh.wall_id "
            "JOIN drainage_aggregates a ON w.wall_id=a.wall_id "
            "ORDER BY w.wall_id",
            "/tmp/_t_cap.csv",
        )
        for r in rows:
            wid = r[0]
            wl = float(r[1])
            pd = float(r[2])
            ps = float(r[3])
            mn = float(r[4])
            wsp = float(r[5])
            wd = float(r[6])
            wcd = float(r[7])
            agg_t = float(r[8])
            k_agg = float(r[9])
            data = _load(wid)
            head = data["peak_phreatic_height_m"]
            area = math.pi * (pd / 2.0) ** 2
            radius = pd / 4.0
            q_pipe = (1.0 / mn) * area * radius ** (2.0 / 3.0) * math.sqrt(ps)
            n_weeps = wl / wsp
            weep_area = math.pi * (wd / 2.0) ** 2
            q_per_weep = wcd * weep_area * math.sqrt(2.0 * G_ACC * head) if head > 0 else 0.0
            q_weep = n_weeps * q_per_weep
            q_agg = k_agg * agg_t * ps * wl
            expected = q_pipe + q_weep + q_agg
            assert math.isclose(
                data["drain_capacity_m3_per_s"], expected, rel_tol=1e-5, abs_tol=1e-9
            ), f"{wid}: drain_capacity expected {expected}, got {data['drain_capacity_m3_per_s']}"

    def test_is_adequate_logic(self, derby) -> None:
        """is_adequate iff peak_phreatic ≤ critical_height AND capacity ≥ peak_inflow."""
        rows = derby.export(
            "SELECT wall_id, critical_height_m FROM walls ORDER BY wall_id",
            "/tmp/_t_crit.csv",
        )
        crit = {r[0]: float(r[1]) for r in rows}
        for wid in WALL_IDS:
            data = _load(wid)
            head_ok = data["peak_phreatic_height_m"] <= crit[wid]
            flow_ok = data["drain_capacity_m3_per_s"] >= data["peak_inflow_m3_per_s"]
            assert data["is_adequate"] is bool(head_ok and flow_ok), (
                f"{wid}: is_adequate disagrees with derived value"
            )

    def test_analyze_reads_from_derby(self, derby) -> None:
        """analyze must source wall geometry from derby — perturbing height_m in derby must shift undrained_max_force_kn_per_m on rerun."""
        wid = "W001"
        out_path = f"/app/out/seepage_{wid}.json"
        original_h = float(
            derby.scalar(f"SELECT height_m FROM walls WHERE wall_id='{wid}'")
        )
        perturbed_h = original_h * 1.5
        try:
            derby.exec(
                f"UPDATE walls SET height_m = {perturbed_h} WHERE wall_id='{wid}'"
            )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )
            with open(out_path) as f:
                data = json.load(f)
            expected = 0.5 * GAMMA_W * perturbed_h * perturbed_h
            assert math.isclose(
                data["undrained_max_force_kn_per_m"], expected, rel_tol=1e-4
            ), (
                f"analyze did not reflect derby update: expected {expected}, "
                f"got {data['undrained_max_force_kn_per_m']}"
            )
        finally:
            derby.exec(
                f"UPDATE walls SET height_m = {original_h} WHERE wall_id='{wid}'"
            )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )

    def test_peak_phreatic_monotone_in_k_sat(self, derby) -> None:
        """halving k_sat for a wall must not decrease peak_phreatic_height_m on rerun."""
        wid = "W005"  # low-K wall, transient response responds clearly
        out_path = f"/app/out/seepage_{wid}.json"
        original_k = float(derby.scalar(
            f"SELECT k_sat_m_per_s FROM backfill_soils WHERE wall_id='{wid}'"
        ))
        with open(out_path) as f:
            baseline = json.load(f)
        baseline_h = baseline["peak_phreatic_height_m"]
        try:
            derby.exec(
                f"UPDATE backfill_soils SET k_sat_m_per_s = {original_k / 2.0} WHERE wall_id='{wid}'"
            )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )
            with open(out_path) as f:
                perturbed = json.load(f)
            assert perturbed["peak_phreatic_height_m"] >= baseline_h - 1e-6, (
                f"halving k_sat decreased peak_phreatic from {baseline_h} to "
                f"{perturbed['peak_phreatic_height_m']}"
            )
        finally:
            derby.exec(
                f"UPDATE backfill_soils SET k_sat_m_per_s = {original_k} WHERE wall_id='{wid}'"
            )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )

    def test_peak_phreatic_strictly_positive(self, derby) -> None:
        """every wall has nonzero rainfall and finite k_sat, so peak_phreatic_height_m must be strictly greater than zero."""
        non_positive: list[tuple[str, float]] = []
        for wid in WALL_IDS:
            data = _load(wid)
            peak = data["peak_phreatic_height_m"]
            if peak <= 0.0:
                non_positive.append((wid, peak))
        assert not non_positive, (
            "peak_phreatic_height_m must be strictly positive per instruction.md "
            f"(non-zero storms and finite conductivity). offending walls: {non_positive}"
        )

    def test_peak_phreatic_below_wall_height(self, derby) -> None:
        """peak head above the drain cannot exceed the wall height itself."""
        rows = derby.export(
            "SELECT wall_id, height_m FROM walls ORDER BY wall_id",
            "/tmp/_t_h2.csv",
        )
        heights = {r[0]: float(r[1]) for r in rows}
        violations: list[tuple[str, float, float]] = []
        for wid in WALL_IDS:
            data = _load(wid)
            peak = data["peak_phreatic_height_m"]
            if peak > heights[wid]:
                violations.append((wid, peak, heights[wid]))
        assert not violations, (
            "peak_phreatic_height_m exceeds wall height — physically impossible: "
            + ", ".join(f"{w}: peak={p:.3f} > h={h:.3f}" for w, p, h in violations)
        )

    def test_analyze_batch_processes_all_walls(self, derby) -> None:
        """drainage-cli analyze without --wall processes every wall in one pass and refreshes all 30 seepage files."""
        out_paths = [f"/app/out/seepage_{wid}.json" for wid in WALL_IDS]
        for p in out_paths:
            if os.path.isfile(p):
                os.remove(p)
        for p in out_paths:
            assert not os.path.isfile(p), f"precondition: {p} should be absent"
        subprocess.run(
            ["/app/bin/drainage-cli", "analyze"],
            check=True,
            timeout=900,
        )
        missing = [p for p in out_paths if not os.path.isfile(p)]
        assert not missing, (
            f"drainage-cli analyze (no --wall) did not regenerate {missing}; "
            f"the batch path must process every wall in the database in a single pass"
        )
        for wid in WALL_IDS:
            data = _load(wid)
            for field in REQUIRED_FIELDS:
                assert field in data, f"batch-regenerated {wid}: missing {field}"
            assert data["wall_id"] == wid
            assert data["peak_phreatic_height_m"] > 0.0, (
                f"batch run produced non-positive peak_phreatic for {wid}"
            )

    def test_peak_phreatic_responds_to_specific_yield(self, derby) -> None:
        """doubling specific_yield must materially decrease peak_phreatic_height_m on rerun."""
        wid = "W003"
        out_path = f"/app/out/seepage_{wid}.json"
        original_sy = float(derby.scalar(
            f"SELECT specific_yield FROM backfill_soils WHERE wall_id='{wid}'"
        ))
        with open(out_path) as f:
            baseline = json.load(f)
        baseline_h = baseline["peak_phreatic_height_m"]
        try:
            derby.exec(
                f"UPDATE backfill_soils SET specific_yield={original_sy * 2.0} "
                f"WHERE wall_id='{wid}'"
            )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )
            with open(out_path) as f:
                perturbed = json.load(f)
            new_h = perturbed["peak_phreatic_height_m"]
            assert new_h < baseline_h * 0.95, (
                f"doubling specific_yield for {wid} barely changed peak head "
                f"({baseline_h:.4f} -> {new_h:.4f}); a transient seepage model must "
                f"consume specific_yield as a storage parameter, so a closed-form "
                f"steady-state formula independent of Sy is not acceptable"
            )
        finally:
            derby.exec(
                f"UPDATE backfill_soils SET specific_yield={original_sy} "
                f"WHERE wall_id='{wid}'"
            )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )

    def test_peak_phreatic_matches_reference_simulation(self, derby) -> None:
        """peak_phreatic_height_m must match a 1D transient seepage reference within a generous tolerance."""
        wall_rows = derby.export(
            "SELECT w.wall_id, w.height_m, w.backfill_width_m, "
            "b.k_sat_m_per_s, b.specific_yield "
            "FROM walls w JOIN backfill_soils b ON w.wall_id=b.wall_id "
            "ORDER BY w.wall_id",
            "/tmp/_t_walls_ref.csv",
        )
        wall_params = {
            r[0]: (float(r[1]), float(r[2]), float(r[3]), float(r[4]))
            for r in wall_rows
        }
        storm_rows = derby.export(
            "SELECT wall_id, time_hr, intensity_mm_per_hr "
            "FROM design_storms ORDER BY wall_id, time_hr",
            "/tmp/_t_storms_ref.csv",
        )
        storms: dict[str, list[tuple[float, float]]] = {}
        for r in storm_rows:
            storms.setdefault(r[0], []).append((float(r[1]), float(r[2])))

        def interp(s: list[tuple[float, float]], t_hr: float) -> float:
            if not s:
                return 0.0
            if t_hr <= s[0][0]:
                return s[0][1]
            if t_hr >= s[-1][0]:
                return s[-1][1]
            for k in range(1, len(s)):
                if t_hr <= s[k][0]:
                    span = s[k][0] - s[k - 1][0]
                    if span <= 0:
                        return s[k][1]
                    frac = (t_hr - s[k - 1][0]) / span
                    return s[k - 1][1] + frac * (s[k][1] - s[k - 1][1])
            return s[-1][1]

        def reference_peak(
            h_wall: float, length: float, k_sat: float, sy: float,
            storm: list[tuple[float, float]],
        ) -> float:
            if not storm or length <= 0 or sy <= 0 or k_sat <= 0:
                return 0.0
            h_bar = h_wall / 2.0
            diffusivity = k_sat * h_bar / sy
            if diffusivity <= 0:
                return 0.0
            end_s = storm[-1][0] * 3600.0
            if end_s <= 0:
                return 0.0
            tau = length * length / diffusivity
            i_peak = max(p[1] for p in storm)
            if end_s > 5.0 * tau:
                # Diffusion is fast relative to storm duration: peak head sits at
                # the linearized steady-state response under peak recharge.
                i_peak_ms = i_peak / 1000.0 / 3600.0
                return i_peak_ms * length * length / (2.0 * k_sat * h_bar)
            n = 40
            dx = length / (n - 1)
            dt = 0.45 * dx * dx / diffusivity
            h = [0.0] * n
            h_new = [0.0] * n
            h_max = 0.0
            t = 0.0
            inv_dx2 = 1.0 / (dx * dx)
            while t < end_s:
                i_ms = interp(storm, t / 3600.0) / 1000.0 / 3600.0
                source = i_ms / sy
                for j in range(1, n - 1):
                    h_new[j] = h[j] + dt * (
                        diffusivity * (h[j - 1] - 2.0 * h[j] + h[j + 1]) * inv_dx2
                        + source
                    )
                h_new[n - 1] = 0.0
                h_new[0] = h_new[1]
                local_max = h_new[0]
                for j in range(1, n):
                    if h_new[j] > local_max:
                        local_max = h_new[j]
                if local_max > h_max:
                    h_max = local_max
                h, h_new = h_new, h
                t += dt
            return h_max

        failures: list[tuple[str, float, float]] = []
        for wid in WALL_IDS:
            h_wall, length, k_sat, sy = wall_params[wid]
            ref = reference_peak(h_wall, length, k_sat, sy, storms[wid])
            actual = _load(wid)["peak_phreatic_height_m"]
            if not math.isclose(actual, ref, rel_tol=0.6, abs_tol=0.6):
                failures.append((wid, ref, actual))
        assert not failures, (
            "peak_phreatic_height_m disagrees with the 1D transient seepage reference "
            "by more than the allowed margin; a closed-form approximation will not "
            f"reproduce the integrated dynamics. offending walls (wid, ref, actual): {failures}"
        )

    def test_peak_phreatic_responds_to_storm_intensity(self, derby) -> None:
        """tripling every hyetograph sample for a wall must materially raise peak head."""
        wid = "W003"  # low-K, gravity wall — clear transient response
        out_path = f"/app/out/seepage_{wid}.json"
        baseline_peak = _load(wid)["peak_phreatic_height_m"]
        original_rows = derby.export(
            f"SELECT time_hr, intensity_mm_per_hr FROM design_storms "
            f"WHERE wall_id='{wid}' ORDER BY time_hr",
            "/tmp/_t_storm_orig.csv",
        )
        original = [(float(r[0]), float(r[1])) for r in original_rows]
        try:
            derby.exec(
                f"UPDATE design_storms SET intensity_mm_per_hr = "
                f"intensity_mm_per_hr * 3.0 WHERE wall_id='{wid}'"
            )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )
            with open(out_path) as f:
                amplified = json.load(f)
            amplified_peak = amplified["peak_phreatic_height_m"]
            assert amplified_peak >= baseline_peak * 1.3 or (
                amplified_peak - baseline_peak >= 0.2
            ), (
                f"tripling the storm hyetograph for {wid} barely changed peak "
                f"head ({baseline_peak:.4f} -> {amplified_peak:.4f}); the agent "
                f"is not actually integrating rainfall through the seepage model"
            )
        finally:
            for t_hr, i_mmph in original:
                derby.exec(
                    f"UPDATE design_storms SET intensity_mm_per_hr={i_mmph} "
                    f"WHERE wall_id='{wid}' AND time_hr={t_hr}"
                )
            subprocess.run(
                ["/app/bin/drainage-cli", "analyze", "--wall", wid],
                check=True,
                timeout=180,
            )

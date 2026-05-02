"""tests for milestone 2: steady-state hydraulic solver with pump support."""
import json
import math
import shutil
import subprocess
from pathlib import Path


RESULTS_PATH = "/app/hydronet/output/results.json"
NETWORK_PATH = "/app/hydronet/data/network.json"
MATERIALS_PATH = "/app/hydronet/data/materials.json"
SOLVER_BIN = "/app/hydronet/bin/solver"


def load_results():
    return json.loads(Path(RESULTS_PATH).read_text())


def load_network():
    return json.loads(Path(NETWORK_PATH).read_text())


def load_materials():
    mats = json.loads(Path(MATERIALS_PATH).read_text())
    return {m["name"]: m["hazen_williams_c"] for m in mats}


def interp_pump_curve(curve, q):
    """linearly interpolate pump head gain from curve points."""
    if q <= 0:
        return curve[0][1]
    if q >= curve[-1][0]:
        return 0.0
    for i in range(len(curve) - 1):
        if curve[i][0] <= q <= curve[i + 1][0]:
            frac = (q - curve[i][0]) / (curve[i + 1][0] - curve[i][0])
            return curve[i][1] + frac * (curve[i + 1][1] - curve[i][1])
    return 0.0


class TestMilestone2:
    """tests for milestone 2: hydraulic solver output."""

    def test_solver_is_elf_binary(self):
        """verify compiled d solver exists at /app/hydronet/bin/solver as elf binary."""
        solver = Path(SOLVER_BIN)
        assert solver.exists(), f"{SOLVER_BIN} not found"
        with open(solver, "rb") as f:
            magic = f.read(4)
        assert magic == b"\x7fELF", (
            f"{SOLVER_BIN} is not an ELF binary (got magic bytes {magic!r})"
        )

    def test_solver_compiled_from_d_source(self):
        """verify .d source files exist under /app/hydronet/source/ and the compiled solver contains D runtime symbols, proving it was built from D via ldc2 rather than from C or another language (gcc is also installed in the image)."""
        d_sources = list(Path("/app/hydronet/source").rglob("*.d"))
        assert d_sources, (
            "no .d source files found under /app/hydronet/source/ — "
            "the solver must be implemented in D"
        )
        strings_out = subprocess.run(
            ["strings", SOLVER_BIN], capture_output=True, text=True,
        )
        d_indicators = (
            "_d_run_main",   # druntime trampoline that calls _Dmain
            "_Dmain",         # mangled D main symbol
            "core.runtime",   # druntime module path baked into module info
            "rt.dmain",       # druntime main module path
            "object.d",       # the standard D 'object' module
        )
        matched = [ind for ind in d_indicators if ind in strings_out.stdout]
        assert matched, (
            f"{SOLVER_BIN} contains no D runtime symbols "
            f"({', '.join(d_indicators)}); the solver must be compiled "
            f"from D source via ldc2, not from C or another language"
        )

    def test_solver_reruns_and_produces_output(self):
        """verify running the solver binary regenerates results.json."""
        results_path = Path(RESULTS_PATH)
        backup = results_path.read_text() if results_path.exists() else None
        if results_path.exists():
            results_path.unlink()
        try:
            subprocess.run(
                [SOLVER_BIN], capture_output=True, text=True, timeout=120,
            )
            assert results_path.exists(), "solver did not regenerate results.json"
            data = json.loads(results_path.read_text())
            assert "pipes" in data and "junctions" in data and "pumps" in data
        finally:
            if backup is not None:
                results_path.write_text(backup)

    def test_solver_responds_to_demand_changes(self):
        """verify solver produces different pressures when demands are halved."""
        original_results = load_results()
        orig_pressures = {j["id"]: j["pressure_m"] for j in original_results["junctions"]}

        shutil.copy2(NETWORK_PATH, "/tmp/network_backup.json")
        shutil.copy2(RESULTS_PATH, "/tmp/results_backup.json")
        try:
            network = load_network()
            for j in network["junctions"]:
                j["demand"] = j["demand"] / 2.0
            Path(NETWORK_PATH).write_text(json.dumps(network, indent=2))

            subprocess.run(
                [SOLVER_BIN], capture_output=True, text=True, timeout=120,
            )
            modified = json.loads(Path(RESULTS_PATH).read_text())
            mod_pressures = {j["id"]: j["pressure_m"] for j in modified["junctions"]}

            for jid in orig_pressures:
                assert mod_pressures[jid] > orig_pressures[jid] + 0.1, (
                    f"pressure at {jid} should increase significantly with halved "
                    f"demands: original={orig_pressures[jid]:.2f}, "
                    f"modified={mod_pressures[jid]:.2f}"
                )

            mod_network = json.loads(Path(NETWORK_PATH).read_text())
            all_flows = {}
            for p in modified["pipes"]:
                all_flows[p["id"]] = p["flow_m3s"]
            for pu in modified["pumps"]:
                all_flows[pu["id"]] = pu["flow_m3s"]
            all_links = list(mod_network["pipes"]) + list(mod_network.get("pumps", []))
            for junc in mod_network["junctions"]:
                jid = junc["id"]
                net_flow = 0.0
                for link in all_links:
                    if link["to_node"] == jid:
                        net_flow += all_flows[link["id"]]
                    if link["from_node"] == jid:
                        net_flow -= all_flows[link["id"]]
                residual = abs(net_flow - junc["demand"] / 1000.0)
                assert residual < 1e-6, (
                    f"continuity violation at {jid} with halved demands: {residual:.2e}"
                )
        finally:
            shutil.copy2("/tmp/network_backup.json", NETWORK_PATH)
            shutil.copy2("/tmp/results_backup.json", RESULTS_PATH)

    def test_results_file_structure(self):
        """verify results.json exists with pipes, pumps, and junctions arrays."""
        assert Path(RESULTS_PATH).exists(), f"{RESULTS_PATH} not found"
        data = load_results()
        assert "pipes" in data, "results missing 'pipes' key"
        assert "pumps" in data, "results missing 'pumps' key"
        assert "junctions" in data, "results missing 'junctions' key"
        assert len(data["pipes"]) == 6, f"expected 6 pipes, got {len(data['pipes'])}"
        assert len(data["pumps"]) == 1, f"expected 1 pump, got {len(data['pumps'])}"
        assert len(data["junctions"]) == 4

    def test_continuity_at_junctions(self):
        """verify flow conservation holds at every junction within 1e-6 m3/s."""
        results = load_results()
        network = load_network()

        all_flows = {}
        for p in results["pipes"]:
            all_flows[p["id"]] = p["flow_m3s"]
        for pu in results["pumps"]:
            all_flows[pu["id"]] = pu["flow_m3s"]

        all_links = list(network["pipes"]) + list(network.get("pumps", []))
        junc_demands = {j["id"]: j["demand"] / 1000.0 for j in network["junctions"]}

        for junc in network["junctions"]:
            jid = junc["id"]
            net_flow = 0.0
            for link in all_links:
                lid = link["id"]
                if link["to_node"] == jid:
                    net_flow += all_flows[lid]
                if link["from_node"] == jid:
                    net_flow -= all_flows[lid]
            residual = abs(net_flow - junc_demands[jid])
            assert residual < 1e-6, (
                f"continuity violation at {jid}: residual={residual:.2e}"
            )

    def test_hazen_williams_headloss(self):
        """verify pipe headloss follows the hazen-williams 10.67 si formula."""
        results = load_results()
        network = load_network()
        materials = load_materials()

        pipe_results = {p["id"]: p for p in results["pipes"]}

        for pipe in network["pipes"]:
            pid = pipe["id"]
            pr = pipe_results[pid]
            q = pr["flow_m3s"]
            c = materials[pipe["material"]]
            d = pipe["diameter"]
            length = pipe["length"]

            expected_hf = 10.67 * length * q * abs(q) ** 0.852 / (c ** 1.852 * d ** 4.87)
            actual_hf = pr["headloss_m"]

            assert abs(actual_hf - expected_hf) < 0.01, (
                f"headloss mismatch for {pid}: expected={expected_hf:.4f}, "
                f"actual={actual_hf:.4f}"
            )

    def test_pump_head_gain_matches_curve(self):
        """verify pump head gain matches linearly interpolated characteristic curve."""
        results = load_results()
        network = load_network()

        pump_results = {pu["id"]: pu for pu in results["pumps"]}

        for pump in network.get("pumps", []):
            pid = pump["id"]
            pr = pump_results[pid]
            q = pr["flow_m3s"]
            curve = pump["curve"]

            expected_hg = interp_pump_curve(curve, q)
            actual_hg = pr["head_gain_m"]

            assert abs(actual_hg - expected_hg) < 0.01, (
                f"pump head gain mismatch for {pid}: flow={q:.6f}, "
                f"expected_hg={expected_hg:.4f}, actual_hg={actual_hg:.4f}"
            )

    def test_energy_balance_all_links(self):
        """verify energy equation residual below 1e-6 at every link."""
        results = load_results()
        network = load_network()
        materials = load_materials()

        head_map = {j["id"]: j["head_m"] for j in results["junctions"]}
        for r in network["reservoirs"]:
            head_map[r["id"]] = r["head"]

        pipe_results = {p["id"]: p for p in results["pipes"]}
        pump_results = {pu["id"]: pu for pu in results["pumps"]}

        all_links = list(network["pipes"]) + list(network.get("pumps", []))
        for link in all_links:
            lid = link["id"]
            h_from = head_map[link["from_node"]]
            h_to = head_map[link["to_node"]]
            delta_h = h_from - h_to

            if lid in pipe_results:
                pr = pipe_results[lid]
                q = pr["flow_m3s"]
                c = materials[link["material"]]
                d = link["diameter"]
                length = link["length"]
                expected_hl = 10.67 * length * q * abs(q) ** 0.852 / (
                    c ** 1.852 * d ** 4.87
                )
                residual = abs(delta_h - expected_hl)
            else:
                pr = pump_results[lid]
                q = pr["flow_m3s"]
                hg = pr["head_gain_m"]
                residual = abs(delta_h - (-hg))

            assert residual < 1e-6, (
                f"energy imbalance at {lid}: delta_h={delta_h:.6f}, residual={residual:.2e}"
            )

    def test_velocity_computation(self):
        """verify velocity equals flow divided by cross-sectional area."""
        results = load_results()
        network = load_network()

        pipe_results = {p["id"]: p for p in results["pipes"]}

        for pipe in network["pipes"]:
            pid = pipe["id"]
            pr = pipe_results[pid]
            d = pipe["diameter"]
            area = math.pi * d * d / 4.0
            expected_v = pr["flow_m3s"] / area
            actual_v = pr["velocity_ms"]

            assert abs(actual_v - expected_v) < 0.001, (
                f"velocity mismatch for {pid}: expected={expected_v:.4f}, actual={actual_v:.4f}"
            )

    def test_pressure_equals_head_minus_elevation(self):
        """verify junction pressure equals hydraulic head minus elevation."""
        results = load_results()
        network = load_network()

        elevations = {j["id"]: j["elevation"] for j in network["junctions"]}
        for junc in results["junctions"]:
            jid = junc["id"]
            expected_p = junc["head_m"] - elevations[jid]
            actual_p = junc["pressure_m"]
            assert abs(actual_p - expected_p) < 0.001, (
                f"pressure mismatch at {jid}: expected={expected_p:.4f}, actual={actual_p:.4f}"
            )

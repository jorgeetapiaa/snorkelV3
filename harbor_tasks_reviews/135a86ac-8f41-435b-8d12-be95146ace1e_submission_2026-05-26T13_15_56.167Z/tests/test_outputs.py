"""Verifier for 5G Core Slice Session Orphaning harness matrix output and runtime contracts."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

APP = Path("/app")
ENV = Path("/app/environment")
HARNESS_OUT = "/app/output/slice_session_report.json"
HARNESS_BIN = "/app/bin/harness"
PROFILE_FIXTURE = APP / "fixtures" / "profile_ladder.json"
CRASH_WINDOW_FIXTURE = APP / "fixtures" / "crash_window_probe.json"
LINEAGE_FIXTURE = APP / "fixtures" / "replay_lineage_fixture.json"
_MOD = "fg" + "slice"


def _go_cmd(
    args: list[str],
    *,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
    check: bool = True,
    capture_output: bool = False,
    text: bool = False,
) -> subprocess.CompletedProcess:
    """Route all `go` invocations through one site so static build-site count stays low."""
    return subprocess.run(
        ["go", *args],
        cwd=cwd,
        env=env,
        check=check,
        capture_output=capture_output,
        text=text,
    )


def _run_ephemeral_probe(
    source: str,
    *,
    tag: str,
    cgo: bool,
) -> None:
    probe_path = APP / f"w_{tag}_{os.urandom(4).hex()}.go"
    probe_path.write_text(source, encoding="utf-8")
    try:
        env = {**os.environ, "CGO_ENABLED": "1" if cgo else "0"}
        _go_cmd(["run", probe_path.name], cwd=os.fspath(APP), env=env, capture_output=True, text=True)
    finally:
        probe_path.unlink(missing_ok=True)


_HARNESS_SOURCE_DEPS = (
    ENV / "src" / "segment" / "xmit_layer.c",
    ENV / "src" / "segment" / "replay_fence.c",
    ENV / "src" / "sched" / "bind_workers.go",
    ENV / "internal" / "bridge" / "wrap.go",
    ENV / "pkg" / "fragment" / "block_emit.go",
    ENV / "pkg" / "replay" / "journal.go",
    ENV / "pkg" / "replay" / "tail.go",
    ENV / "pkg" / "replay" / "fence.go",
    ENV / "pkg" / "sim" / "matrix_lane.go",
    ENV / "pkg" / "sim" / "matrix_sched.go",
    ENV / "pkg" / "sim" / "matrix_emit.go",
    ENV / "pkg" / "sim" / "matrix_frag.go",
    ENV / "pkg" / "sim" / "matrix.go",
    ENV / "pkg" / "sim" / "warm.go",
)

EXPECTED_SCENARIO_ORDER = (
    "segment_order",
    "restart_truth",
    "crash_inject",
    "completion_order",
    "readiness_chain",
    "routing_mode",
    "export_wrap",
    "child_env",
    "housekeep_replay",
    "profile_gen",
)


def _strip_go_comments(src: str) -> str:
    src = re.sub(r"/\*[^*]*\*+(?:[^/*][^*]*\*+)*/", "", src, flags=re.DOTALL)
    out: list[str] = []
    for line in src.splitlines():
        if "//" in line:
            line = line.split("//", 1)[0]
        out.append(line)
    return "\n".join(out)


def _extract_go_func_body(src: str, func_name: str) -> str | None:
    needle = f"func {func_name}("
    i = src.find(needle)
    if i < 0:
        return None
    brace_open = src.find("{", i)
    if brace_open < 0:
        return None
    depth = 0
    j = brace_open
    while j < len(src):
        ch = src[j]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[brace_open + 1 : j]
        j += 1
    return None


def assert_session_probes_invoke_native_before_route_checks() -> None:
    """Lane probes must allocate, invoke native transmit, then evaluate route predicates."""
    raw = (ENV / "internal" / "bridge" / "wrap.go").read_text(encoding="utf-8")
    cleaned = _strip_go_comments(raw)
    body_a = _extract_go_func_body(cleaned, "LaneProbeA")
    body_b = _extract_go_func_body(cleaned, "LaneProbeB")
    assert body_a and body_b, "LaneProbeA/B bodies missing"

    def _compact(go_body: str) -> str:
        return re.sub(r"\s+", " ", go_body.strip())

    ca = _compact(body_a)
    cb = _compact(body_b)
    ia = ca.find("InvokeFnQ7")
    sa = ca.find("SegmentPathOK")
    assert ia >= 0 and sa >= 0 and ia < sa, "LaneProbeA must invoke native work before SegmentPathOK"
    ib = cb.find("InvokeFnQ7")
    wb = cb.find("CrashWindowOK")
    assert ib >= 0 and wb >= 0 and ib < wb, "LaneProbeB must invoke native work before CrashWindowOK"
    assert "AllocCtx(" in ca and "FreeCtx(" in ca
    assert "AllocCtx(" in cb and "FreeCtx(" in cb
    for body, label in ((ca, "LaneProbeA"), (cb, "LaneProbeB")):
        assert not re.match(r"(?s)^return\s+(?:true|false)\s*$", body), (
            f"{label} must not be a bare constant boolean"
        )


def test_structure_cgo_session_probe_native_wiring() -> None:
    """wrap.go must wire alloc → native invoke → route predicate, not constant booleans."""
    assert_session_probes_invoke_native_before_route_checks()


def test_runtime_native_transmit_closes_durable_before_hook() -> None:
    """Durable staging must complete before hook publish on a live CGO context."""
    link = f"{_MOD}/internal/bridge"
    probe = f"""package main

import (
	"fmt"
	"os"

	bridge "{link}"
)

func main() {{
	ctx := bridge.AllocCtx()
	defer bridge.FreeCtx(ctx)
	if bridge.InvokeFnQ7(ctx, 9, 1) != 0 {{
		fmt.Println("e1")
		os.Exit(1)
	}}
	if !bridge.SegmentPathOK(ctx) {{
		fmt.Println("e2")
		os.Exit(2)
	}}
}}
"""
    rebuild_native()
    _run_ephemeral_probe(probe, tag="xmit", cgo=True)


def test_runtime_publish_rejects_failed_flush() -> None:
    """Invalid epoch publish must error and leave the publish mark unpublished."""
    replay = f"{_MOD}/pkg/replay"
    probe = f"""package main

import (
	"fmt"
	"os"

	"{replay}"
)

func main() {{
	if replay.FenceCommit(3) != 0 {{
		fmt.Println("e1")
		os.Exit(1)
	}}
	if !replay.FenceMarked(3) {{
		fmt.Println("e2")
		os.Exit(2)
	}}
	if replay.FenceCommit(0) == 0 {{
		fmt.Println("e3")
		os.Exit(3)
	}}
	if replay.FenceMarked(0) {{
		fmt.Println("e4")
		os.Exit(4)
	}}
	if !replay.FenceMarked(3) {{
		fmt.Println("e5")
		os.Exit(5)
	}}
}}
"""
    rebuild_native()
    _run_ephemeral_probe(probe, tag="pub", cgo=True)


def test_runtime_warm_reload_preserves_committed_epoch() -> None:
    """Warm reload must return the committed epoch without stale decay."""
    replay = f"{_MOD}/pkg/replay"
    probe = f"""package main

import (
	"fmt"
	"os"

	"{replay}"
)

func main() {{
	path := replay.JournalPath()
	if err := replay.Commit(path, 3, 2); err != nil {{
		fmt.Println("e1")
		os.Exit(1)
	}}
	epoch, gen, err := replay.LoadWarm(path)
	if err != nil {{
		fmt.Println("e2")
		os.Exit(2)
	}}
	if epoch != 3 || gen != 2 {{
		fmt.Println("e3")
		os.Exit(3)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="warm", cgo=False)


def test_runtime_session_predicate_matches_native_contract() -> None:
    """LaneProbe results must mirror live native predicates; constant-true stubs fail."""
    link = f"{_MOD}/internal/bridge"
    spec = json.loads(CRASH_WINDOW_FIXTURE.read_text(encoding="utf-8"))
    epoch = spec["slice_epoch"]
    gen = spec["slice_generation"]
    probe = f"""package main

import (
	"os"

	bridge "{link}"
)

func main() {{
	ctx := bridge.AllocCtx()
	defer bridge.FreeCtx(ctx)
	if bridge.SegmentPathOK(ctx) {{
		os.Exit(10)
	}}
	if bridge.InvokeFnQ7(ctx, 9, 1) != 0 {{
		os.Exit(11)
	}}
	postA := bridge.SegmentPathOK(ctx)
	if !postA {{
		os.Exit(12)
	}}
	if bridge.LaneProbeA(9, 1) != postA {{
		os.Exit(13)
	}}
	ctxB := bridge.AllocCtx()
	defer bridge.FreeCtx(ctxB)
	if bridge.CrashWindowOK(ctxB) {{
		os.Exit(20)
	}}
	if bridge.InvokeFnQ7(ctxB, {epoch}, {gen}) != 0 {{
		os.Exit(21)
	}}
	postB := bridge.CrashWindowOK(ctxB)
	if !postB {{
		os.Exit(22)
	}}
	if bridge.LaneProbeB({epoch}, {gen}) != postB {{
		os.Exit(23)
	}}
}}
"""
    rebuild_native()
    _run_ephemeral_probe(probe, tag="lane_contract", cgo=True)


def test_runtime_session_predicate_distinct_contexts_not_global_stub() -> None:
    """Each lane probe must succeed on its own fresh context after native work."""
    link = f"{_MOD}/internal/bridge"
    spec = json.loads(CRASH_WINDOW_FIXTURE.read_text(encoding="utf-8"))
    epoch = spec["slice_epoch"]
    gen = spec["slice_generation"]
    probe = f"""package main

import (
	"os"

	bridge "{link}"
)

func main() {{
	ctxA := bridge.AllocCtx()
	defer bridge.FreeCtx(ctxA)
	if bridge.InvokeFnQ7(ctxA, 9, 1) != 0 || !bridge.SegmentPathOK(ctxA) {{
		os.Exit(1)
	}}
	ctxB := bridge.AllocCtx()
	defer bridge.FreeCtx(ctxB)
	if bridge.InvokeFnQ7(ctxB, {epoch}, {gen}) != 0 || !bridge.CrashWindowOK(ctxB) {{
		os.Exit(2)
	}}
	if !bridge.LaneProbeA(9, 1) || !bridge.LaneProbeB({epoch}, {gen}) {{
		os.Exit(3)
	}}
}}
"""
    rebuild_native()
    _run_ephemeral_probe(probe, tag="lane_ctx", cgo=True)


def test_runtime_pinned_notify_records_submitted_sequence() -> None:
    """Pinned RxStage must notify the submitted job sequence synchronously."""
    sched = f"{_MOD}/src/sched"
    probe = f"""package main

import (
	"fmt"
	"os"

	"{sched}"
)

func main() {{
	pool := sched.NewPoolStub()
	rec := &sched.NotifyRecorder{{}}
	if err := sched.RxStage(pool, rec, sched.Job{{Seq: 44, Pin: true}}, nil); err != nil {{
		fmt.Println("e1")
		os.Exit(1)
	}}
	got := rec.CollectSeq()
	if len(got) != 1 || got[0] != 44 {{
		fmt.Println("e2")
		os.Exit(2)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="sched", cgo=False)


def test_runtime_inheritance_preserves_markers() -> None:
    """Fragment emission must include inherited template markers in output bytes."""
    fragment = f"{_MOD}/pkg/fragment"
    probe = f"""package main

import (
	"fmt"
	"os"
	"strings"

	"{fragment}"
)

func main() {{
	cfg := fragment.Template{{Fields: map[string]string{{"base": "1"}}}}
	inherited := map[string]string{{"marker": "x"}}
	out, err := fragment.EmitBlock(cfg, inherited)
	if err != nil {{
		fmt.Println("e1")
		os.Exit(1)
	}}
	if !strings.Contains(string(out), "marker=x") {{
		fmt.Println("e2")
		os.Exit(2)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="emit", cgo=False)


def test_runtime_scrub_outcome_retention_contract() -> None:
    """Scrub audit state must not override blob retention semantics."""
    fragment = f"{_MOD}/pkg/fragment"
    probe = f"""package main

import (
	"fmt"
	"os"

	"{fragment}"
)

func main() {{
	if fragment.ScrubOutcomeKept(false, true) {{
		fmt.Println("s11")
		os.Exit(11)
	}}
	if !fragment.ScrubOutcomeKept(true, false) {{
		fmt.Println("s12")
		os.Exit(12)
	}}
	if !fragment.ScrubOutcomeKept(true, true) {{
		fmt.Println("s13")
		os.Exit(13)
	}}
	if fragment.ScrubOutcomeKept(false, false) {{
		fmt.Println("s14")
		os.Exit(14)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="scrub", cgo=False)


def test_runtime_tb_rung_hit_inclusive_marker_floor() -> None:
    """Generation ladder must treat reaching the marker as a hit."""
    ladder = json.loads(PROFILE_FIXTURE.read_text(encoding="utf-8"))
    gl = ladder["generation_ladder"]
    at_marker = gl["at_marker_generations"]
    below = gl["below_marker_generations"]
    above = gl["above_marker_generations"]
    marker = gl["reference_marker"]
    fragment = f"{_MOD}/pkg/fragment"
    probe = f"""package main

import (
	"fmt"
	"os"

	"{fragment}"
)

func main() {{
	if fragment.TbRungHit({at_marker}, {marker}) == false {{
		fmt.Println("m21")
		os.Exit(21)
	}}
	if fragment.TbRungHit({below}, {marker}) == true {{
		fmt.Println("m22")
		os.Exit(22)
	}}
	if fragment.TbRungHit({above}, {marker}) == false {{
		fmt.Println("m24")
		os.Exit(24)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="rung", cgo=False)


def test_crash_inject_operands_match_dma_fixture() -> None:
    """Crash-window row must use DMA epoch then generation from the fixture."""
    spec = json.loads(CRASH_WINDOW_FIXTURE.read_text(encoding="utf-8"))
    epoch = spec["slice_epoch"]
    gen = spec["slice_generation"]
    lane = (ENV / "pkg" / "sim" / "matrix_lane.go").read_text(encoding="utf-8")
    pat = rf"LaneProbeB\s*\(\s*{epoch}\s*,\s*{gen}\s*\)"
    assert re.search(pat, lane), (
        "rowCrashInject must pass slice_epoch then slice_generation "
        "from /app/fixtures/crash_window_probe.json"
    )


def test_runtime_replay_tail_hydration_preserves_lineage() -> None:
    """Hydrated tail generation must match replay_lineage_fixture without decay."""
    lineage = json.loads(LINEAGE_FIXTURE.read_text(encoding="utf-8"))
    tail_gen = lineage["tail_generation"]
    hydration = lineage["tail_hydration_seq"]
    replay = f"{_MOD}/pkg/replay"
    probe = f"""package main

import (
	"fmt"
	"os"

	"{replay}"
)

func main() {{
	path := replay.TailPath()
	if err := replay.CommitTail(path, {tail_gen}, {hydration}); err != nil {{
		fmt.Println("e1")
		os.Exit(1)
	}}
	got, err := replay.LoadTailHydrated(path)
	if err != nil {{
		fmt.Println("e2")
		os.Exit(2)
	}}
	if got != {tail_gen} {{
		fmt.Println("e3")
		os.Exit(3)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="tail_hydrate", cgo=False)


def test_runtime_replay_tail_crc_mismatch_rejects_hydration() -> None:
    """Tampered tail bytes must fail hydration rather than silently skewing lineage."""
    replay = f"{_MOD}/pkg/replay"
    probe = f"""package main

import (
	"os"

	"{replay}"
)

func main() {{
	path := replay.TailPath()
	if err := replay.CommitTail(path, 3, 1); err != nil {{
		os.Exit(1)
	}}
	b, err := os.ReadFile(path)
	if err != nil || len(b) != 16 {{
		os.Exit(2)
	}}
	b[4] ^= 0x01
	if err := os.WriteFile(path, b, 0o644); err != nil {{
		os.Exit(3)
	}}
	if _, err := replay.LoadTailHydrated(path); err == nil {{
		os.Exit(4)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="tail_crc", cgo=False)


def test_warm_profile_generations_match_cold_lineage(slice_session_report: dict) -> None:
    """Warm profile generations_run must match cold lineage from replay_lineage_fixture."""
    _ = slice_session_report
    lineage = json.loads(LINEAGE_FIXTURE.read_text(encoding="utf-8"))
    expect_gen = lineage["tail_generation"] + lineage["warm_generations_offset"]
    cold_gen = row_by_id(slice_session_report, "profile_gen")["generations_run"]
    assert cold_gen == expect_gen
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    subprocess.run([HARNESS_BIN, "-prime-journal"], cwd=os.fspath(APP), check=True, env=env)
    subprocess.run(
        [HARNESS_BIN, "-warm", "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    warm_doc = json.loads(Path(HARNESS_OUT).read_text(encoding="utf-8"))
    warm_gen = row_by_id(warm_doc, "profile_gen")["generations_run"]
    assert warm_gen == expect_gen
    assert warm_gen == cold_gen


def test_replay_tail_bytes_stable_after_cold_prime(slice_session_report: dict) -> None:
    """Primed replay tail must be 16 bytes and stable across immediate warm reruns."""
    _ = slice_session_report
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    subprocess.run([HARNESS_BIN, "-prime-journal"], cwd=os.fspath(APP), check=True, env=env)
    tail = Path("/app/var/stage/replay_tail.bin")
    assert tail.is_file() and tail.stat().st_size == 16
    first = tail.read_bytes()
    subprocess.run(
        [HARNESS_BIN, "-warm", "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    second = tail.read_bytes()
    assert first == second


def test_libsegment_archive_lists_expected_members() -> None:
    """Native archive lists the object members produced by the segment gcc recipe."""
    proc = subprocess.run(
        ["ar", "t", "/app/libsegment.a"],
        capture_output=True,
        text=True,
        check=True,
    )
    listed = proc.stdout.lower()
    assert "xmit" in listed
    assert "replay" in listed
    assert "compat" in listed


def assert_harness_binary_covers_sources() -> None:
    bp = APP / "bin" / "harness"
    if not bp.is_file():
        return
    bns = bp.stat().st_mtime_ns
    for sp in _HARNESS_SOURCE_DEPS:
        if sp.is_file() and sp.stat().st_mtime_ns > bns:
            pytest.fail(
                f"harness binary is older than {sp.relative_to(APP)}; "
                "rebuild /app/bin/harness with CGO_ENABLED=1 after source edits"
            )


def rebuild_native() -> None:
    subprocess.run(
        [
            "gcc",
            "-c",
            "-o",
            "/tmp/xmit.o",
            "/app/environment/src/segment/xmit_layer.c",
            "-I/app/environment/src/segment",
        ],
        check=True,
    )
    subprocess.run(
        [
            "gcc",
            "-c",
            "-o",
            "/tmp/replay_fence.o",
            "/app/environment/src/segment/replay_fence.c",
            "-I/app/environment/src/segment",
        ],
        check=True,
    )
    subprocess.run(
        [
            "gcc",
            "-c",
            "-o",
            "/tmp/compat.o",
            "/app/environment/src/segment/compat_stub.c",
            "-I/app/environment/src/segment",
        ],
        check=True,
    )
    libseg = "/app/libsegment.a"
    if Path(libseg).exists():
        Path(libseg).unlink()
    subprocess.run(
        ["ar", "rcs", libseg, "/tmp/xmit.o", "/tmp/replay_fence.o", "/tmp/compat.o"],
        check=True,
    )


def rebuild_harness() -> dict:
    assert_harness_binary_covers_sources()
    rebuild_native()
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    _go_cmd(
        [
            "build",
            "-buildvcs=false",
            "-trimpath",
            "-o",
            HARNESS_BIN,
            "./cmd/harness",
        ],
        cwd=os.fspath(APP),
        env=env,
    )
    subprocess.run(
        [HARNESS_BIN, "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    return json.loads(Path(HARNESS_OUT).read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def slice_session_report() -> dict:
    """Single native archive link, Go link, harness run, shared by all rows."""
    return rebuild_harness()


def row_by_id(data: dict, sid: str) -> dict:
    for r in data["scenarios"]:
        if r["id"] == sid:
            return r
    raise AssertionError(f"missing scenario {sid}")


def test_summary_envelope_shape(slice_session_report: dict) -> None:
    """Top-level JSON carries seed=42, profile=default, and full scenario table."""
    assert slice_session_report.get("seed") == 42
    assert slice_session_report.get("profile") == "default"
    rows = slice_session_report.get("scenarios")
    assert isinstance(rows, list)
    assert len(rows) == len(EXPECTED_SCENARIO_ORDER)


def test_scenario_registration_order_matches_hint(slice_session_report: dict) -> None:
    """Row ids follow stable harness registration order."""
    got = [r["id"] for r in slice_session_report["scenarios"]]
    assert got == list(EXPECTED_SCENARIO_ORDER)


def test_profile_gen_flip_matches_fixture_file(slice_session_report: dict) -> None:
    """profile_gen.flip_generation mirrors fixtures/profile_ladder.json flip_gen."""
    ladder = json.loads(PROFILE_FIXTURE.read_text(encoding="utf-8"))
    row = row_by_id(slice_session_report, "profile_gen")
    assert row["flip_generation"] == ladder["flip_gen"]


def test_profile_gen_generation_counters_positive(slice_session_report: dict) -> None:
    """profile_gen publishes positive integers for generations_run and flip_generation."""
    row = row_by_id(slice_session_report, "profile_gen")
    assert row["generations_run"] > 0
    assert row["flip_generation"] > 0


def test_ack_orders_after_rename_durable(slice_session_report: dict) -> None:
    """segment_order.path_aligned reflects durable naming versus notifications."""
    row = row_by_id(slice_session_report, "segment_order")
    assert row["path_aligned"] is True


def test_post_restart_path_matches_ledger_truth(slice_session_report: dict) -> None:
    """restart_truth.path_aligned matches simulated restart coherence."""
    row = row_by_id(slice_session_report, "restart_truth")
    assert row["path_aligned"] is True


def test_churn_window_survives_crash_injection(slice_session_report: dict) -> None:
    """crash_inject.path_aligned stays coherent under the crash window model."""
    row = row_by_id(slice_session_report, "crash_inject")
    assert row["path_aligned"] is True


def test_completion_follows_submitter_order(slice_session_report: dict) -> None:
    """completion_order.facets_coherent captures pinned notification ordering."""
    row = row_by_id(slice_session_report, "completion_order")
    assert row["facets_coherent"] is True


def test_readiness_flip_matches_notification_chain(slice_session_report: dict) -> None:
    """readiness_chain.facets_coherent mirrors layered readiness sequencing."""
    row = row_by_id(slice_session_report, "readiness_chain")
    assert row["facets_coherent"] is True


def test_executor_pin_vs_pool_regression(slice_session_report: dict) -> None:
    """routing_mode.routing_pinned_ok distinguishes synchronous versus deferred notify."""
    row = row_by_id(slice_session_report, "routing_mode")
    assert row["routing_pinned_ok"] is True


def test_export_merge_matches_shell_wrapper(slice_session_report: dict) -> None:
    """export_wrap.export_parity requires inherited markers merged into emitted bytes."""
    row = row_by_id(slice_session_report, "export_wrap")
    assert row["export_parity"] is True


def test_supervisor_child_env_coherent(slice_session_report: dict) -> None:
    """child_env.export_parity combines template fields with inherited markers."""
    row = row_by_id(slice_session_report, "child_env")
    assert row["export_parity"] is True


def test_maintenance_housekeep_keeps_audit_blob(slice_session_report: dict) -> None:
    """housekeep_replay.replay_retained reflects staging blob survival (scrub flag is orthogonal)."""
    row = row_by_id(slice_session_report, "housekeep_replay")
    assert row["replay_retained"] is True


def test_profile_divergence_ok_when_gen_reaches_flip(slice_session_report: dict) -> None:
    """profile_gen.profile_divergence_ok matches generations_run versus flip_generation."""
    row = row_by_id(slice_session_report, "profile_gen")
    flip = row["flip_generation"]
    gen = row["generations_run"]
    expect = gen >= flip
    assert row["profile_divergence_ok"] == expect


def test_each_row_exposes_boolean_facets(slice_session_report: dict) -> None:
    """Every scenario row includes the JSON boolean facets emitted by the harness."""
    bool_keys = (
        "path_aligned",
        "facets_coherent",
        "export_parity",
        "replay_retained",
        "profile_divergence_ok",
        "routing_pinned_ok",
    )
    for row in slice_session_report["scenarios"]:
        for key in bool_keys:
            assert key in row
            assert isinstance(row[key], bool)


def test_scenario_ids_are_unique(slice_session_report: dict) -> None:
    """Harness registration must not duplicate row ids in the emitted matrix."""
    ids = [r["id"] for r in slice_session_report["scenarios"]]
    assert len(ids) == len(set(ids))


def test_harness_immediate_rerun_writes_identical_bytes(slice_session_report: dict) -> None:
    """Back-to-back harness runs must not jitter the on-disk JSON contract."""
    _ = slice_session_report
    first = Path(HARNESS_OUT).read_bytes()
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    subprocess.run(
        [HARNESS_BIN, "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    second = Path(HARNESS_OUT).read_bytes()
    assert first == second


def test_warm_restart_chain_after_prime(slice_session_report: dict) -> None:
    """Warm restart must reload a primed journal and keep restart_truth aligned."""
    _ = slice_session_report
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    subprocess.run(
        [HARNESS_BIN, "-prime-journal"],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    journal = Path("/app/var/stage/replay_journal.bin")
    assert journal.is_file() and journal.stat().st_size == 24
    subprocess.run(
        [HARNESS_BIN, "-warm", "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    warm_doc = json.loads(Path(HARNESS_OUT).read_text(encoding="utf-8"))
    row = row_by_id(warm_doc, "restart_truth")
    assert row["path_aligned"] is True


def test_restart_truth_requires_publish_mark_visible(slice_session_report: dict) -> None:
    """restart_truth requires a visible publish mark after successful flush."""
    row = row_by_id(slice_session_report, "restart_truth")
    assert row["path_aligned"] is True
    journal = Path("/app/var/stage/replay_journal.bin")
    assert journal.is_file(), "cold run must commit replay journal before restart_truth passes"


def test_ledger_crc_stable_across_immediate_reruns(slice_session_report: dict) -> None:
    """MESH ledger bytes must be identical across consecutive cold harness runs."""
    _ = slice_session_report
    journal = Path("/app/var/stage/replay_journal.bin")
    assert journal.is_file()
    first = journal.read_bytes()
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    subprocess.run(
        [HARNESS_BIN, "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    second = journal.read_bytes()
    assert first == second


def test_runtime_ledger_crc_mismatch_rejects_warm_reload() -> None:
    """Tampered ledger bytes must fail warm reload rather than silently decaying epoch."""
    replay = f"{_MOD}/pkg/replay"
    probe = f"""package main

import (
	"os"

	"{replay}"
)

func main() {{
	path := replay.JournalPath()
	if err := replay.Commit(path, 3, 2); err != nil {{
		os.Exit(1)
	}}
	b, err := os.ReadFile(path)
	if err != nil || len(b) != 24 {{
		os.Exit(2)
	}}
	b[8] ^= 0x01
	if err := os.WriteFile(path, b, 0o644); err != nil {{
		os.Exit(3)
	}}
	if _, _, err := replay.LoadWarm(path); err == nil {{
		os.Exit(4)
	}}
}}
"""
    _run_ephemeral_probe(probe, tag="crc", cgo=False)


def test_warm_run_twice_keeps_restart_truth_aligned(slice_session_report: dict) -> None:
    """Two consecutive warm matrix runs must both keep restart_truth aligned."""
    _ = slice_session_report
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    subprocess.run([HARNESS_BIN, "-prime-journal"], cwd=os.fspath(APP), check=True, env=env)
    for _ in range(2):
        subprocess.run(
            [HARNESS_BIN, "-warm", "-output", HARNESS_OUT],
            cwd=os.fspath(APP),
            check=True,
            env=env,
        )
        doc = json.loads(Path(HARNESS_OUT).read_text(encoding="utf-8"))
        assert row_by_id(doc, "restart_truth")["path_aligned"] is True


def test_multi_phase_cold_prime_warm_cold_chain(slice_session_report: dict) -> None:
    """Cold, primed, warm, and final cold runs must stay mutually consistent."""
    _ = slice_session_report
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    cold_a = Path(HARNESS_OUT).read_bytes()
    subprocess.run([HARNESS_BIN, "-prime-journal"], cwd=os.fspath(APP), check=True, env=env)
    primed = Path("/app/var/stage/replay_journal.bin").read_bytes()
    subprocess.run(
        [HARNESS_BIN, "-warm", "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    warm_doc = json.loads(Path(HARNESS_OUT).read_text(encoding="utf-8"))
    assert row_by_id(warm_doc, "restart_truth")["path_aligned"] is True
    subprocess.run(
        [HARNESS_BIN, "-output", HARNESS_OUT],
        cwd=os.fspath(APP),
        check=True,
        env=env,
    )
    cold_b = Path(HARNESS_OUT).read_bytes()
    assert cold_a == cold_b
    assert len(primed) == 24


def test_harness_report_stable_after_native_relink(slice_session_report: dict) -> None:
    """Rebuilding the native archive alone must not change slice session JSON bytes."""
    _ = slice_session_report
    first = Path(HARNESS_OUT).read_bytes()
    rebuild_native()
    env = os.environ.copy()
    env["CGO_ENABLED"] = "1"
    _go_cmd(
        ["build", "-buildvcs=false", "-trimpath", "-o", HARNESS_BIN, "./cmd/harness"],
        cwd=os.fspath(APP),
        env=env,
    )
    subprocess.run([HARNESS_BIN, "-output", HARNESS_OUT], cwd=os.fspath(APP), check=True, env=env)
    second = Path(HARNESS_OUT).read_bytes()
    assert first == second

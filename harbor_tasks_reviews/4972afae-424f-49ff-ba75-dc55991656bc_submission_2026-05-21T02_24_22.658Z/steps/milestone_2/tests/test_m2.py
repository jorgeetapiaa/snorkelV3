"""Verify the milestone 2 evidence-bundle intervals match the canonical findings."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def _verify_go_used_for_milestone(required_refs: list[str]) -> None:
    """Reject placeholder Go stubs alongside a non-Go solution. Walks /app
    for a .go file that simultaneously (a) declares `package main` + `func
    main(`, (b) is at least 1500 bytes of source, (c) imports
    `encoding/binary`, (d) references every entry in `required_refs`
    (e.g. ['m1.json', 'm2.json'] — M2 reads m1.json and writes m2.json),
    and (e) compiles cleanly via `go build` (standalone, or via parent
    dir for multi-file programs). Failure messages list every candidate's
    rejection reason."""
    min_source_bytes = 1500
    required_import = "encoding/binary"
    go_files = list(Path("/app").rglob("*.go"))
    assert go_files, (
        "No .go source files under /app; the instruction requires Go for "
        "the computation"
    )
    go_bin = shutil.which("go") or "/usr/local/go/bin/go"
    assert Path(go_bin).is_file() and os.access(go_bin, os.X_OK), (
        f"Go toolchain not available at {go_bin}; container defect"
    )
    candidates: list[tuple[Path, str]] = []
    for f in go_files:
        try:
            text = f.read_text(errors="ignore")
        except OSError:
            continue
        if "package main" in text and "func main(" in text:
            candidates.append((f, text))
    assert candidates, (
        "No .go file under /app declares `package main` AND `func main(`; "
        "the instruction requires Go for the computation"
    )
    rejection_reasons: list[str] = []
    for f, text in candidates:
        if len(text) < min_source_bytes:
            rejection_reasons.append(
                f"{f}: source only {len(text)} bytes "
                f"(< {min_source_bytes}); appears to be a placeholder stub"
            )
            continue
        if required_import not in text:
            rejection_reasons.append(
                f"{f}: missing `{required_import}` import; binary SDF "
                "parsing requires it"
            )
            continue
        missing_ref = next((r for r in required_refs if r not in text), None)
        if missing_ref is not None:
            rejection_reasons.append(
                f"{f}: does not reference `{missing_ref}`; M2 must read "
                "m1.json AND write m2.json from Go"
            )
            continue
        with tempfile.TemporaryDirectory() as td:
            env = {
                **os.environ,
                "HOME": td,
                "GOPATH": os.path.join(td, "gopath"),
                "GOCACHE": os.path.join(td, "gocache"),
            }
            build_target = os.path.join(td, "build")
            try:
                r1 = subprocess.run(
                    [go_bin, "build", "-o", build_target, str(f)],
                    cwd=str(f.parent),
                    capture_output=True,
                    timeout=120,
                    env=env,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                rejection_reasons.append(f"{f}: standalone build error: {exc}")
                continue
            if r1.returncode == 0 and os.path.exists(build_target):
                return
            try:
                r2 = subprocess.run(
                    [go_bin, "build", "-o", build_target, "."],
                    cwd=str(f.parent),
                    capture_output=True,
                    timeout=120,
                    env=env,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                rejection_reasons.append(f"{f}: parent-dir build error: {exc}")
                continue
            if r2.returncode == 0 and os.path.exists(build_target):
                return
            rejection_reasons.append(
                f"{f}: did not compile standalone or via parent dir "
                f"(stderr: {r1.stderr[:200]!r} / {r2.stderr[:200]!r})"
            )
    raise AssertionError(
        "No .go file under /app passed every Go-language gate "
        f"(>= {min_source_bytes} bytes, imports `{required_import}`, "
        f"references {required_refs}, compiles via `go build`). "
        f"Reasons: {'; '.join(rejection_reasons)}"
    )


CANONICAL_AFFECTED_SHARDS = {3, 7, 11}

CANONICAL_INTERVALS = [
    (3, 400, 406),
    (3, 1200, 1206),
    (7, 850, 856),
    (7, 1600, 1606),
    (11, 1100, 1106),
]

SDF_HASHES = {
    "shard_00.sdf": "e0ab92fd45f885432c3c1c9da8bced99e861f29300310af9b37e8fd842e9179e",
    "shard_01.sdf": "68efa71db20799cf2dfece86124092a077ffb017de5fb54844e64e99c3426e65",
    "shard_02.sdf": "ed36a11cbe4f9ab34fef6f75d7cf9c9dec890db49dd6a837a95c006f65ebd17c",
    "shard_03.sdf": "71335692e9d950c1b6bc8e79559eae70d669fc30b157d9162deea88f71e3cf23",
    "shard_04.sdf": "147ada0e8a64591c28d34747129fcf8c36b5b5ce4acd205fea160789eda765f3",
    "shard_05.sdf": "0497659d3f71bdad935aef469e45da6737921c93112b48f63c991939b1a07bfb",
    "shard_06.sdf": "9a6ee2b479c6562ac536b240344c5bbad2794fe9d0173c0cc20ad89294c82617",
    "shard_07.sdf": "4a54fe7f8a456000c1c57ff3853b0f2904d958d75743c499c13945b35104b441",
    "shard_08.sdf": "f388f7ad2d1facc4a802705eed9ef61835db71c071293db3d28205cad180b962",
    "shard_09.sdf": "6ecefec6adc625a86e05910d3d2042d4b1e4e1423b99ff7381a6e39e41bd1c81",
    "shard_10.sdf": "f86f2c208e5eb8fdec1c13390f62e962eb6bc32d583c62ebd960811a8cfe4f56",
    "shard_11.sdf": "0578d384503c1976f762d3943fa661ca8c4ed0c501cc51531c9e9d8b438536a8",
    "shard_12.sdf": "6fddb967540b38c837c9ae043f133b8b6f9d2e9646d2a0bb43d958e185d22278",
    "shard_13.sdf": "747bec3fb432710b16a93be011505ec4cc0ca06f5523b43f9fe534eab5c78854",
    "shard_14.sdf": "df6524cc4feb69ec2c007da6d555e6a429dcc215c717d4791011824a6ca71057",
    "shard_15.sdf": "221ae31299f81f26c1c8719e3d44ab6941b442713788548594e9021903688827",
}

FP_HASHES = {
    "shard_00.csv": "2c0ce8ecc267c3022a7183128d85f13f0c33712c668cc7b818a5cf34cc88af6b",
    "shard_01.csv": "b23ef51cc205b698204f065489849d27a180cf08384e076a266b310d46ef5f83",
    "shard_02.csv": "603af67200fda0b3d115970c4990b34e874b3f59075d91e7406cf4caef16d0de",
    "shard_03.csv": "f73bb71d609e4828a3609db2a4fba942d6b170998c1bd15261c66fb167d38b85",
    "shard_04.csv": "6de79056a1bc40da9c2429c85ba150f8242d254911ca4305381cd8faa2edf789",
    "shard_05.csv": "e4933930747c07ca19c63477c92d1873fa74cc2a1e6eb95ded3b228ff57b2bb5",
    "shard_06.csv": "0882de7c3fff76bbaabcc63d1ae28a64b953b25948e27c94635eef68713b6efd",
    "shard_07.csv": "4c2ca2169db122b0a342a2a07a1a4e89fef83737a9b35dc593b59e0ba14db414",
    "shard_08.csv": "58b7463ee3a0f604c2cd3999d4c1a0c1d86f371219751d231a4c8b92421fc889",
    "shard_09.csv": "b90646beece3b3255c174d65c848af345bb301d6e0c9f175fe7c2df11fd9e51c",
    "shard_10.csv": "45f99b0fc895c881035365cc71b1c32fa4d0aa7405fd381d41ea9d712ffeb3e3",
    "shard_11.csv": "4bba62f7e3020d14957e8ee92944f79e186a66137cca83cb4ef1074fc4ab04d7",
    "shard_12.csv": "7089a6a347161196c8b507382c4d5eecaaa20d2fd4db5747831ea5bbeb27b8b6",
    "shard_13.csv": "d9ee2b26bd883289a9f8d0241cf556b21e3e98f11a6ca47566aadfdb551f86e9",
    "shard_14.csv": "d139fb60fca2d30c38610384eac3a5dc5524351058d8aceded7a51fbfd2e5fd3",
    "shard_15.csv": "8d5c4a3b65b3ec7ec9cab8b396d6fcf2334697830c70c9c0f833d7548b7cf809",
}


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


class TestMilestone2:
    """Milestone 2 assertions."""

    def test_telemetry_unmodified(self) -> None:
        """Every shipped telemetry file matches its byte-level reference hash."""
        sdf_root = Path("/app") / "data" / "sdf"
        fp_root = Path("/app") / "data" / "state_fingerprints"
        for name, expected in SDF_HASHES.items():
            got = _sha(sdf_root / name)
            assert got == expected, f"{name} telemetry has been modified"
        for name, expected in FP_HASHES.items():
            got = _sha(fp_root / name)
            assert got == expected, f"{name} fingerprint stream has been modified"

    def test_m1_output_still_present(self) -> None:
        """The prior stage's output file is not clobbered, parses as JSON,
        and still carries the M1 schema (affected_shards list of ints and
        a 64-hex bundle_a_digest string). Existence alone is satisfied by
        an empty placeholder, so we re-validate the shape here."""
        prior = Path("/app/output/m1.json")
        assert prior.exists(), f"{prior} was clobbered"
        try:
            content = json.loads(prior.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            raise AssertionError(
                f"{prior} no longer contains valid JSON: {exc}"
            ) from None
        assert isinstance(content, dict), (
            f"{prior} must remain a JSON object after M2, got {type(content).__name__}"
        )
        assert "affected_shards" in content, (
            f"{prior} lost the affected_shards key after M2"
        )
        shards = content["affected_shards"]
        assert isinstance(shards, list) and all(
            isinstance(s, int) and not isinstance(s, bool) for s in shards
        ), f"{prior} affected_shards no longer a list of ints"
        assert "bundle_a_digest" in content, (
            f"{prior} lost the bundle_a_digest key after M2"
        )
        digest = content["bundle_a_digest"]
        assert isinstance(digest, str) and len(digest) == 64, (
            f"{prior} bundle_a_digest no longer a 64-char hex string"
        )

    def test_output_exists(self) -> None:
        """Agent wrote the milestone 2 output file at the documented path."""
        path = Path("/app/output/m2.json")
        assert path.exists(), f"missing {path}"

    def test_output_is_object(self) -> None:
        """Output is valid JSON and the top level is an object."""
        path = Path("/app/output/m2.json")
        out = json.loads(path.read_text())
        assert isinstance(out, dict), f"{path} must be a JSON object"

    def test_output_schema(self) -> None:
        """Output has shard_intervals list with shard_id/start_step/end_step ints."""
        path = Path("/app/output/m2.json")
        out = json.loads(path.read_text())
        assert "shard_intervals" in out, "missing shard_intervals key"
        intervals = out["shard_intervals"]
        assert isinstance(intervals, list), "shard_intervals must be a list"
        assert len(intervals) > 0, "shard_intervals must not be empty"
        for item in intervals:
            assert isinstance(item, dict), (
                f"interval entry must be an object, got {item!r}"
            )
            for key in ("shard_id", "start_step", "end_step"):
                assert key in item, f"interval missing {key!r}"
                assert isinstance(item[key], int) and not isinstance(item[key], bool), (
                    f"{key} must be int, got {type(item[key]).__name__}"
                )
            assert item["end_step"] >= item["start_step"], (
                f"end_step must be >= start_step in {item!r}"
            )

    def test_go_source_exists(self) -> None:
        """Agent used Go as required: at least one .go file under /app must
        declare `package main` + `func main(`, be substantive (>= 1500
        bytes), import `encoding/binary`, reference BOTH `m1.json` (chain
        read) and `m2.json` (deliverable), and compile via `go build`. A
        placeholder stub containing only the string markers does NOT
        satisfy."""
        _verify_go_used_for_milestone(["m1.json", "m2.json"])

    def test_output_sorted(self) -> None:
        """Intervals are sorted ascending by shard_id, then by start_step."""
        path = Path("/app/output/m2.json")
        intervals = json.loads(path.read_text())["shard_intervals"]
        keys = [(iv["shard_id"], iv["start_step"]) for iv in intervals]
        assert keys == sorted(keys), (
            f"intervals not sorted by shard_id, then start_step: {keys}"
        )

    def test_intervals_match_canonical(self) -> None:
        """The set of affected shards equals canonical, the agent's interval count
        equals the canonical count, and every agent interval matches a canonical
        interval exactly on both shard_id, start_step, and end_step. M3 hashes the
        agent's m2.json values verbatim against a canonical digest, so endpoint
        slack here would make M3 unsolvable.
        """
        path = Path("/app/output/m2.json")
        out = json.loads(path.read_text())
        intervals = out["shard_intervals"]

        agent_shards = {iv["shard_id"] for iv in intervals}
        assert agent_shards == CANONICAL_AFFECTED_SHARDS, (
            f"affected shard set wrong: agent {sorted(agent_shards)} vs "
            f"canonical {sorted(CANONICAL_AFFECTED_SHARDS)}"
        )

        expected_count = len(CANONICAL_INTERVALS)
        actual_count = len(intervals)
        assert actual_count == expected_count, (
            f"interval count {actual_count} differs from canonical {expected_count}"
        )

        agent_set = {
            (iv["shard_id"], iv["start_step"], iv["end_step"]) for iv in intervals
        }
        canonical_set = set(CANONICAL_INTERVALS)
        assert agent_set == canonical_set, (
            f"intervals do not match canonical exactly: "
            f"missing {sorted(canonical_set - agent_set)}, "
            f"extra {sorted(agent_set - canonical_set)}"
        )

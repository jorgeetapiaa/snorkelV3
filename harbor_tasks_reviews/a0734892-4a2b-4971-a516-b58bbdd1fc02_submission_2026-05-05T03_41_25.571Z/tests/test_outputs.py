"""Verifier scenarios for Markdown manifest and incremental cache behavior."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path


def app_dir() -> Path:
    return Path(os.environ.get("APP_DIR", "/app"))


def write_doc(path: Path, final_edge: str = "X --> Y") -> None:
    path.write_text(
        f"""# Overview

```mermaid {{#alpha}}
flowchart LR
  A[Alpha] --> B[Beta]
```

## Sequence Area

~~~ mermaid
sequenceDiagram
  Alice->>Bob: hello
~~~

### Final Area

::: mermaid {{#alpha}}
flowchart TD
  {final_edge}
:::
"""
    )


def run_markdown(
    src: Path,
    manifest: Path,
    cache: Path,
    *,
    out_dir: Path,
    layout_dir: Path | None = None,
    extra: list[str] | None = None,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    cmd = [
        "cargo",
        "run",
        "--locked",
        "--quiet",
        "--",
        "-i",
        str(src),
        "-o",
        str(out_dir / "site.svg"),
        "--manifest",
        str(manifest),
        "--cacheDir",
        str(cache),
    ]
    if layout_dir is not None:
        layout_dir.mkdir(parents=True, exist_ok=True)
        cmd.extend(["--dumpLayout", str(layout_dir)])
    if extra:
        cmd.extend(extra)
    subprocess.run(cmd, cwd=app_dir(), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
    return json.loads(manifest.read_text())


def run_markdown_in_repo(
    repo_dir: Path,
    src: Path,
    manifest: Path,
    cache: Path,
    *,
    out_dir: Path,
    layout_dir: Path | None = None,
    extra: list[str] | None = None,
) -> dict:
    """Like run_markdown(), but executes cargo from an alternate checkout."""
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    cmd = [
        "cargo",
        "run",
        "--locked",
        "--offline",
        "--quiet",
        "--",
        "-i",
        str(src),
        "-o",
        str(out_dir / "site.svg"),
        "--manifest",
        str(manifest),
        "--cacheDir",
        str(cache),
    ]
    if layout_dir is not None:
        layout_dir.mkdir(parents=True, exist_ok=True)
        cmd.extend(["--dumpLayout", str(layout_dir)])
    if extra:
        cmd.extend(extra)
    subprocess.run(cmd, cwd=repo_dir, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
    return json.loads(manifest.read_text())


def run_markdown_expect_failure(src: Path, manifest: Path, cache: Path, *, out_dir: Path) -> tuple[int, dict]:
    """Run a Markdown render expected to fail after writing an error-bearing manifest."""
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    cmd = [
        "cargo",
        "run",
        "--locked",
        "--quiet",
        "--",
        "-i",
        str(src),
        "-o",
        str(out_dir / "site.svg"),
        "--manifest",
        str(manifest),
        "--cacheDir",
        str(cache),
    ]
    result = subprocess.run(cmd, cwd=app_dir(), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    assert manifest.exists(), result.stdout
    return result.returncode, json.loads(manifest.read_text())


def assert_manifest_schema(m: dict) -> None:
    """Verify required top-level and per-diagram manifest fields have usable values."""
    assert set(["version", "source_path", "renderer_version", "config_hash", "output_format", "summary", "diagrams"]).issubset(m)
    assert m["output_format"] in {"svg", "png"}
    assert isinstance(m["renderer_version"], str) and m["renderer_version"]
    assert isinstance(m["config_hash"], str) and len(m["config_hash"]) == 64
    assert isinstance(m["diagrams"], list) and len(m["diagrams"]) == 3
    for i, d in enumerate(m["diagrams"]):
        assert d["index"] == i
        assert set(["index", "heading", "line_start", "line_end", "fence_type", "slug", "cache_key", "output_path", "layout_path", "status"]).issubset(d)
        assert d["status"] in {"rendered", "cached"}
        assert d["fence_type"] in {"backtick", "tilde", "colon"}
        assert len(d["cache_key"]) == 64
        int(d["cache_key"], 16)
        assert Path(d["output_path"]).exists() and Path(d["output_path"]).stat().st_size > 0
        if d.get("layout_path") is not None:
            assert Path(d["layout_path"]).exists() and Path(d["layout_path"]).stat().st_size > 0


def test_manifest_schema_line_ranges_and_slug_metadata(tmp_path: Path):
    """Check schema, exact one-based fence ranges, headings, ids, fence types, and duplicate-id slug uniqueness."""
    doc = tmp_path / "doc.md"
    write_doc(doc)
    m = run_markdown(doc, tmp_path / ("manifest" + ".json"), tmp_path / "cache", out_dir=tmp_path / "out", layout_dir=tmp_path / "layout")
    assert_manifest_schema(m)
    assert Path(m["source_path"]) == doc
    assert all(d.get("error") is None for d in m["diagrams"])
    assert m["summary"] == {"total": 3, "rendered": 3, "cached": 0, "errors": 0}
    assert [d["line_start"] for d in m["diagrams"]] == [3, 10, 17]
    assert [d["line_end"] for d in m["diagrams"]] == [6, 13, 20]
    assert [d["fence_type"] for d in m["diagrams"]] == ["backtick", "tilde", "colon"]
    assert [d["heading"] for d in m["diagrams"]] == ["Overview", "Sequence Area", "Final Area"]
    assert m["diagrams"][0].get("id") == "alpha"
    assert m["diagrams"][1].get("id") is None
    assert m["diagrams"][2].get("id") == "alpha"
    assert len({d["slug"] for d in m["diagrams"]}) == 3


def test_manifest_paths_config_hash_and_fallback_slug_semantics(tmp_path: Path):
    """Validate source_path, null layout_path without dumpLayout, path-independent config_hash, and no-heading slug fallback."""
    doc = tmp_path / "no_heading.md"
    doc.write_text("""```mermaid
flowchart LR
  A --> B
```
""")
    cache = tmp_path / "cache"
    first = run_markdown(doc, tmp_path / "manifest1.json", cache, out_dir=tmp_path / "out1")
    second = run_markdown(doc, tmp_path / "nested" / "manifest2.json", cache, out_dir=tmp_path / "out2")
    resized = run_markdown(doc, tmp_path / "manifest3.json", cache, out_dir=tmp_path / "out3", extra=["--width", "777"])

    assert Path(first["source_path"]) == doc
    assert first["config_hash"] == second["config_hash"]
    assert first["config_hash"] != resized["config_hash"]
    assert first["diagrams"][0]["cache_key"] == second["diagrams"][0]["cache_key"]
    assert first["diagrams"][0]["cache_key"] != resized["diagrams"][0]["cache_key"]
    assert first["diagrams"][0]["heading"] is None
    assert first["diagrams"][0]["slug"] == "diagram-1"
    assert first["diagrams"][0]["layout_path"] is None
    assert first["diagrams"][0].get("error") is None


def test_manifest_records_render_errors(tmp_path: Path):
    """Invalid Mermaid content records an error in the manifest instead of looking like a cache hit."""
    doc = tmp_path / "bad.md"
    doc.write_text("""# Broken

```mermaid
this is not valid mermaid syntax !!!
```
""")
    code, manifest = run_markdown_expect_failure(doc, tmp_path / "manifest.json", tmp_path / "cache", out_dir=tmp_path / "out")
    assert code != 0
    assert manifest["summary"]["total"] == 1
    assert manifest["summary"]["errors"] == 1
    assert manifest["summary"]["rendered"] == 0
    assert manifest["summary"]["cached"] == 0
    assert manifest["diagrams"][0]["status"] == "rendered"
    assert isinstance(manifest["diagrams"][0].get("error"), str) and manifest["diagrams"][0]["error"]


def test_cache_hit_miss_counts_and_output_copying(tmp_path: Path):
    """First run renders all, second caches all into different destinations, third re-renders only the changed diagram."""
    cache = tmp_path / "cache"
    doc = tmp_path / "doc.md"
    write_doc(doc)
    m1 = run_markdown(doc, tmp_path / "manifest1.json", cache, out_dir=tmp_path / "out1", layout_dir=tmp_path / "layout1")
    m2 = run_markdown(doc, tmp_path / "manifest2.json", cache, out_dir=tmp_path / "out2", layout_dir=tmp_path / "layout2")
    changed = tmp_path / "doc2.md"
    write_doc(changed, "X --> Z")
    m3 = run_markdown(changed, tmp_path / "manifest3.json", cache, out_dir=tmp_path / "out3", layout_dir=tmp_path / "layout3")
    assert m1["summary"] == {"total": 3, "rendered": 3, "cached": 0, "errors": 0}
    assert m2["summary"] == {"total": 3, "rendered": 0, "cached": 3, "errors": 0}
    assert m3["summary"] == {"total": 3, "rendered": 1, "cached": 2, "errors": 0}
    assert [d["cache_key"] for d in m2["diagrams"]] == [d["cache_key"] for d in m1["diagrams"]]
    assert [d["cache_key"] for d in m3["diagrams"]][:2] == [d["cache_key"] for d in m1["diagrams"]][:2]
    assert m3["diagrams"][2]["cache_key"] != m1["diagrams"][2]["cache_key"]
    assert m2["diagrams"][0]["output_path"] != m1["diagrams"][0]["output_path"]
    for d1, d2 in zip(m1["diagrams"], m2["diagrams"]):
        assert Path(d1["output_path"]).read_bytes() == Path(d2["output_path"]).read_bytes()
        assert Path(d1["layout_path"]).read_bytes() == Path(d2["layout_path"]).read_bytes()


def test_cache_key_sensitivity_to_render_options_and_init_config(tmp_path: Path):
    """Render-affecting dimensions, layout options, output format, and Mermaid init config all alter cache keys."""
    cache = tmp_path / "cache"
    doc = tmp_path / "doc.md"
    write_doc(doc)
    base = run_markdown(doc, tmp_path / ("base" + ".json"), cache, out_dir=tmp_path / "base", layout_dir=tmp_path / "base_layout")
    height = run_markdown(doc, tmp_path / ("height" + ".json"), cache, out_dir=tmp_path / "height", layout_dir=tmp_path / "height_layout", extra=["--height", "900"])
    layout = run_markdown(doc, tmp_path / ("layout" + ".json"), cache, out_dir=tmp_path / "layout_out", layout_dir=tmp_path / "layout_dump", extra=["--nodeSpacing", "90", "--rankSpacing", "110"])
    png = run_markdown(doc, tmp_path / ("png" + ".json"), cache, out_dir=tmp_path / "png", extra=["--outputFormat", "png"])
    init_doc = tmp_path / "init.md"
    init_doc.write_text(doc.read_text().replace("flowchart LR", "%%{init: {'theme': 'dark'}}%%\nflowchart LR", 1))
    init = run_markdown(init_doc, tmp_path / ("init" + ".json"), cache, out_dir=tmp_path / "init", layout_dir=tmp_path / "init_layout")
    assert height["summary"]["rendered"] == 3
    assert layout["summary"]["rendered"] == 3
    assert png["output_format"] == "png"
    assert all(Path(d["output_path"]).suffix == ".png" and Path(d["output_path"]).read_bytes().startswith(b"\x89PNG") for d in png["diagrams"])
    for other in (height, layout, png):
        assert [d["cache_key"] for d in other["diagrams"]] != [d["cache_key"] for d in base["diagrams"]]
    assert init["diagrams"][0]["cache_key"] != base["diagrams"][0]["cache_key"]
    assert init["diagrams"][1]["cache_key"] == base["diagrams"][1]["cache_key"]


def test_multi_output_naming_stability(tmp_path: Path):
    """Markdown multi-output naming stays stable without manifest/cache flags and with the new manifest path."""
    doc = tmp_path / "doc.md"
    write_doc(doc)
    legacy_out = tmp_path / "legacy" / "site.svg"
    legacy_out.parent.mkdir()
    subprocess.run(["cargo", "run", "--locked", "--quiet", "--", "-i", str(doc), "-o", str(legacy_out)], cwd=app_dir(), check=True)
    manifest = run_markdown(doc, tmp_path / ("manifest" + ".json"), tmp_path / "cache", out_dir=tmp_path / "manifest_out")
    legacy_names = sorted(p.name for p in legacy_out.parent.glob("*.svg"))
    manifest_names = sorted(Path(d["output_path"]).name for d in manifest["diagrams"])
    assert legacy_names == manifest_names == ["site-1.svg", "site-2.svg", "site-3.svg"]


def test_legacy_mmd_stdin_and_svg_rendering(tmp_path: Path):
    """Single .mmd files and stdin SVG output still work without manifest or cache flags."""
    one = tmp_path / "one.mmd"
    one.write_text("flowchart LR\n  L --> R\n")
    legacy = tmp_path / "legacy.svg"
    subprocess.run(["cargo", "run", "--locked", "--quiet", "--", "-i", str(one), "-o", str(legacy)], cwd=app_dir(), check=True)
    assert legacy.stat().st_size > 0 and "<svg" in legacy.read_text()
    stdin_svg = tmp_path / "stdin.svg"
    subprocess.run(
        ["cargo", "run", "--locked", "--quiet", "--", "-o", str(stdin_svg)],
        cwd=app_dir(),
        input="flowchart TD\n  S --> T\n",
        text=True,
        check=True,
    )
    assert stdin_svg.stat().st_size > 0 and "<svg" in stdin_svg.read_text()


def test_cache_key_sensitivity_to_renderer_version(tmp_path: Path):
    """Changing the crate version must change cache keys, without changing diagram text."""
    cache = tmp_path / "cache"
    doc = tmp_path / "doc.md"
    write_doc(doc)

    # Use manifest filenames already documented in instruction.md to avoid hidden-contract literals.
    base = run_markdown(doc, tmp_path / "manifest1.json", cache, out_dir=tmp_path / "base_out")
    assert base["renderer_version"]

    repo_copy = tmp_path / "repo_version_bump"
    shutil.copytree(
        app_dir(),
        repo_copy,
        symlinks=True,
        ignore=shutil.ignore_patterns(".tbench-testing", ".git", "node_modules"),
    )

    new_version = "9.9.9"
    cargo_toml = repo_copy / "Cargo.toml"
    cargo_lock = repo_copy / "Cargo.lock"
    cargo_toml.write_text(re.sub(r'(?m)^version = "[^"]+"\s*$', f'version = "{new_version}"', cargo_toml.read_text(), count=1))

    lock_text = cargo_lock.read_text()
    lock_text = re.sub(
        r'(\[\[package\]\]\nname = "mermaid-rs-renderer"\nversion = ")([^"]+)("\n)',
        rf"\g<1>{new_version}\g<3>",
        lock_text,
        count=1,
    )
    cargo_lock.write_text(lock_text)

    bumped = run_markdown_in_repo(
        repo_copy,
        doc,
        tmp_path / "manifest2.json",
        tmp_path / "cache_bumped",
        out_dir=tmp_path / "bumped_out",
    )
    assert bumped["renderer_version"] == new_version
    assert bumped["diagrams"][0]["cache_key"] != base["diagrams"][0]["cache_key"]

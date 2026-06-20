from pathlib import Path
import sqlite3
import hashlib

DB = Path(__file__).with_name("package_metadata.db")
if DB.exists():
    DB.unlink()
con = sqlite3.connect(DB)
con.executescript("""
CREATE TABLE releases(package TEXT, version TEXT, backend TEXT, requires_python TEXT, source_hash TEXT, yanked INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(package,version));
CREATE TABLE build_dependencies(package TEXT, version TEXT, dependency TEXT, specifier TEXT, marker TEXT, PRIMARY KEY(package,version,dependency,marker));
CREATE TABLE backend_support(backend TEXT, python_version TEXT, platform TEXT, supported INTEGER NOT NULL, PRIMARY KEY(backend,python_version,platform));
CREATE TABLE historical_failures(package TEXT, version TEXT, python_version TEXT, platform TEXT, backend TEXT, failure_code TEXT, occurred_at TEXT, resolved INTEGER NOT NULL DEFAULT 0);
""")
projects = {
    "core-utils": ("1.4.0", "setuptools.build_meta", []),
    "shared-schema": ("2.1.0", "hatchling.build", []),
    "analytics-core": (
        "3.0.0",
        "hatchling.build",
        ["shared-schema>=2.1", "core-utils>=1.4"],
    ),
    "image-worker": ("2.3.0", "setuptools.build_meta", ["core-utils>=1.4"]),
    "report-api": (
        "4.2.0",
        "flit_core.buildapi",
        ["analytics-core>=3", "shared-schema>=2.1"],
    ),
    "legacy-exporter": ("0.9.0", "setuptools.build_meta", ["core-utils>=1.4"]),
}
for package, (version, backend, deps) in projects.items():
    h = hashlib.sha256((package + ":" + version + ":source").encode()).hexdigest()
    con.execute(
        "INSERT INTO releases VALUES (?,?,?,?,?,0)",
        (package, version, backend, ">=3.11,<3.13", h),
    )
    for dep in deps:
        import re

        m = re.match(r"([A-Za-z0-9_-]+)(.*)", dep)
        con.execute(
            "INSERT INTO build_dependencies VALUES (?,?,?,?,?)",
            (package, version, m.group(1), m.group(2) or "", ""),
        )
# Extra build-time dependencies and decoy releases
con.execute(
    "INSERT INTO build_dependencies VALUES (?,?,?,?,?)",
    (
        "image-worker",
        "2.3.0",
        "cython",
        ">=3.0",
        "python_version == '3.12' and platform_system == 'Linux'",
    ),
)
con.execute(
    "INSERT INTO build_dependencies VALUES (?,?,?,?,?)",
    ("legacy-exporter", "0.9.0", "wheel", ">=0.43", "platform_machine == 'x86_64'"),
)
for row in [
    ("core-utils", "1.5.0", "setuptools.build_meta", ">=3.11", "deadbeef", 1),
    ("shared-schema", "2.2.0", "hatchling.build", ">=3.12", "badcafe", 0),
    ("cython", "3.0.11", "setuptools.build_meta", ">=3.11", "c" * 64, 0),
    ("wheel", "0.43.0", "flit_core.buildapi", ">=3.11", "d" * 64, 0),
]:
    con.execute("INSERT INTO releases VALUES (?,?,?,?,?,?)", row)
for backend in ["setuptools.build_meta", "hatchling.build", "flit_core.buildapi"]:
    for py in ["3.11", "3.12"]:
        for platform in ["linux_x86_64", "macos_arm64"]:
            supported = 1
            if (
                backend == "flit_core.buildapi"
                and py == "3.12"
                and platform == "macos_arm64"
            ):
                supported = 0
            if (
                backend == "hatchling.build"
                and py == "3.11"
                and platform == "macos_arm64"
            ):
                supported = 0
            con.execute(
                "INSERT INTO backend_support VALUES (?,?,?,?)",
                (backend, py, platform, supported),
            )
for row in [
    (
        "image-worker",
        "2.3.0",
        "3.12",
        "linux_x86_64",
        "setuptools.build_meta",
        "ABI_SEGFAULT",
        "2048-01-10T09:00:00Z",
        0,
    ),
    (
        "report-api",
        "4.2.0",
        "3.12",
        "macos_arm64",
        "flit_core.buildapi",
        "BACKEND_UNSUPPORTED",
        "2048-02-12T11:00:00Z",
        0,
    ),
    (
        "analytics-core",
        "3.0.0",
        "3.11",
        "linux_x86_64",
        "hatchling.build",
        "OLD_TOOLCHAIN",
        "2047-02-01T11:00:00Z",
        1,
    ),
]:
    con.execute("INSERT INTO historical_failures VALUES (?,?,?,?,?,?,?,?)", row)
con.commit()
con.close()

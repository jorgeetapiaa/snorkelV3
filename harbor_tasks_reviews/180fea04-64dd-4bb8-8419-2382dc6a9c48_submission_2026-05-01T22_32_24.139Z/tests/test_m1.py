"""tests for milestone 1: litedb schema and data import."""
import json
import subprocess
from pathlib import Path


CLI_PROJECT = "/app/hydronet/litedb-cli"
DB_PATH = "/app/hydronet/network.db"


def run_cli(*args):
    """run the litedb-cli with given arguments and return stdout."""
    result = subprocess.run(
        ["dotnet", "run", "--project", CLI_PROJECT, "--"] + list(args),
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result


class TestMilestone1:
    """tests for milestone 1: litedb cli and data import."""

    def test_database_file_exists(self):
        """verify network.db is created after import."""
        assert Path(DB_PATH).exists(), f"{DB_PATH} does not exist"

    def test_export_junctions(self):
        """verify exported junctions contain correct ids and fields."""
        result = run_cli("export", "junctions")
        assert result.returncode == 0, f"export failed: {result.stderr}"
        data = json.loads(result.stdout)
        assert len(data) == 4, f"expected 4 junctions, got {len(data)}"
        ids = {j["id"] for j in data}
        assert ids == {"J1", "J2", "J3", "J4"}, f"unexpected junction ids: {ids}"
        for j in data:
            assert "elevation" in j, f"junction {j['id']} missing elevation"
            assert "demand" in j, f"junction {j['id']} missing demand"

    def test_export_pipes(self):
        """verify exported pipes contain correct ids and fields."""
        result = run_cli("export", "pipes")
        assert result.returncode == 0, f"export failed: {result.stderr}"
        data = json.loads(result.stdout)
        assert len(data) == 6, f"expected 6 pipes, got {len(data)}"
        ids = {p["id"] for p in data}
        assert ids == {"P1", "P2", "P3", "P4", "P5", "P6"}, f"unexpected pipe ids: {ids}"

    def test_export_pumps(self):
        """verify pumps collection was imported from network data."""
        result = run_cli("export", "pumps")
        assert result.returncode == 0, f"export failed: {result.stderr}"
        data = json.loads(result.stdout)
        assert len(data) == 1, f"expected 1 pump, got {len(data)}"
        assert data[0]["id"] == "PU1"
        assert "curve" in data[0], "pump PU1 missing curve data"
        assert len(data[0]["curve"]) == 4, "pump curve should have 4 points"

    def test_export_materials(self):
        """verify materials catalog was imported correctly."""
        result = run_cli("export", "materials")
        assert result.returncode == 0, f"export failed: {result.stderr}"
        data = json.loads(result.stdout)
        assert len(data) == 5, f"expected 5 materials, got {len(data)}"

    def test_import_with_key_flag(self):
        """verify import with --key flag extracts sub-array from json object."""
        result = run_cli(
            "import", "test_reservoirs",
            "/app/hydronet/data/network.json", "--key", "reservoirs",
        )
        assert result.returncode == 0, f"import --key failed: {result.stderr}"
        result = run_cli("export", "test_reservoirs")
        assert result.returncode == 0, f"export failed: {result.stderr}"
        data = json.loads(result.stdout)
        assert len(data) == 1, f"expected 1 reservoir, got {len(data)}"
        assert data[0]["id"] == "R1"

    def test_export_reservoirs(self):
        """verify reservoirs collection contains the expected reservoir."""
        result = run_cli("export", "reservoirs")
        assert result.returncode == 0, f"export failed: {result.stderr}"
        data = json.loads(result.stdout)
        assert len(data) == 1, f"expected 1 reservoir, got {len(data)}"
        assert data[0]["id"] == "R1"
        assert abs(data[0]["head"] - 100.0) < 0.01

    def test_import_flat_json(self):
        """verify import loads a flat json array without --key flag."""
        result = run_cli(
            "import", "test_materials", "/app/hydronet/data/materials.json",
        )
        assert result.returncode == 0, f"import failed: {result.stderr}"
        result = run_cli("export", "test_materials")
        assert result.returncode == 0, f"export failed: {result.stderr}"
        data = json.loads(result.stdout)
        assert len(data) == 5, f"expected 5 materials, got {len(data)}"

    def test_litedb_package_in_csproj(self):
        """verify the cli project retains the litedb nuget package reference."""
        csproj = Path("/app/hydronet/litedb-cli/litedb-cli.csproj").read_text()
        assert "LiteDB" in csproj, (
            "litedb-cli.csproj does not reference the LiteDB package"
        )

    def test_query_junction_by_id(self):
        """verify querying a single junction by id returns correct data."""
        result = run_cli("query", "junctions", "J1")
        assert result.returncode == 0, f"query failed: {result.stderr}"
        doc = json.loads(result.stdout)
        assert doc["id"] == "J1"
        assert abs(doc["elevation"] - 30.0) < 0.01
        assert abs(doc["demand"] - 60.0) < 0.01

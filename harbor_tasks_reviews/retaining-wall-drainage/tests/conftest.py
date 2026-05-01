import os
import subprocess
import pytest

DB_PATH = "/app/drainage.db"


def _run_ij(script: str) -> str:
    proc = subprocess.run(
        ["ij"],
        input=script,
        capture_output=True,
        text=True,
        timeout=120,
        cwd="/tmp",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ij failed: {proc.stdout}\n{proc.stderr}")
    return proc.stdout


def _export(sql: str, out_path: str) -> list[list[str]]:
    if os.path.exists(out_path):
        os.remove(out_path)
    escaped = sql.replace("'", "''")
    script = (
        f"CONNECT 'jdbc:derby:{DB_PATH}';\n"
        f"CALL SYSCS_UTIL.SYSCS_EXPORT_QUERY("
        f"'{escaped}', '{out_path}', ',', NULL, NULL);\n"
        "DISCONNECT;\nEXIT;\n"
    )
    _run_ij(script)
    rows: list[list[str]] = []
    if not os.path.exists(out_path):
        return rows
    with open(out_path) as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            rows.append([c.strip().strip('"') for c in stripped.split(",")])
    return rows


def _exec(sql: str) -> None:
    script = f"CONNECT 'jdbc:derby:{DB_PATH}';\n{sql};\nDISCONNECT;\nEXIT;\n"
    _run_ij(script)


class Derby:
    def export(self, sql: str, path: str = "/tmp/_t_export.csv") -> list[list[str]]:
        return _export(sql, path)

    def exec(self, sql: str) -> None:
        _exec(sql)

    def count(self, table: str) -> int:
        rows = self.export(f"SELECT COUNT(*) FROM {table}", "/tmp/_t_count.csv")
        assert rows, f"no count returned for {table}"
        return int(rows[0][0])

    def scalar(self, sql: str) -> str:
        rows = self.export(sql, "/tmp/_t_scalar.csv")
        assert rows, f"no result for: {sql}"
        return rows[0][0]


@pytest.fixture(scope="session")
def derby() -> Derby:
    return Derby()

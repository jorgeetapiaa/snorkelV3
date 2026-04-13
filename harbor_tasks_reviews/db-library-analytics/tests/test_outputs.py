"""
test_outputs.py — validates the agent's 4 JSON output files.

Oracle SQL is embedded here; it is the authoritative specification.
Tests load the agent output and compare it to oracle results.
"""

import hashlib
import json
import os
import sqlite3

import pytest

DB = "/app/data/library.db"
OUT = "/app/output"
TODAY = "2024-01-01"
FLOAT_TOL = 0.011  # 1 cent tolerance for float comparisons
DB_SHA256 = "7c663148b93a50e8c2c35790d3649fa249b26db5a7fb83a2198b14e4b2612624"


def test_db_integrity():
    """Verify library.db has not been modified."""
    h = hashlib.sha256()
    with open(DB, "rb") as fh:
        h.update(fh.read())
    assert h.hexdigest() == DB_SHA256, "library.db checksum mismatch — database was modified"


# ─── helpers ────────────────────────────────────────────────────────────────

def load_json(filename: str):
    path = os.path.join(OUT, filename)
    assert os.path.exists(path), f"Missing output file: {path}"
    with open(path) as fh:
        data = json.load(fh)
    assert isinstance(data, list), f"{filename} must be a JSON array, got {type(data).__name__}"
    return data


def db_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def approx_eq(a, b, tol=FLOAT_TOL):
    return abs(float(a) - float(b)) <= tol


# ─── oracle queries ──────────────────────────────────────────────────────────

def oracle_member_stats():
    conn = db_conn()
    rows = conn.execute("""
        WITH stats AS (
            SELECT
                m.member_id,
                m.name,
                m.membership_type,
                COUNT(c.checkout_id)                                       AS total_checkouts,
                COUNT(CASE WHEN c.return_date IS NULL THEN 1 END)          AS active_checkouts,
                COUNT(CASE WHEN c.return_date IS NULL AND c.due_date < :today
                           THEN 1 END)                                     AS overdue_checkouts,
                ROUND(COALESCE(SUM(f.amount), 0.0), 2)                    AS total_fines,
                ROUND(COALESCE(SUM(CASE WHEN f.paid = 0
                                        THEN f.amount ELSE 0 END), 0.0), 2) AS unpaid_fines,
                ROUND(COALESCE(AVG(CASE WHEN c.return_date IS NOT NULL
                    THEN CAST(julianday(c.return_date) - julianday(c.checkout_date) AS REAL)
                    END), 0.0), 2)                                         AS avg_days_borrowed
            FROM members m
            LEFT JOIN checkouts c ON m.member_id = c.member_id
            LEFT JOIN fines f     ON c.checkout_id = f.checkout_id
            GROUP BY m.member_id, m.name, m.membership_type
        )
        SELECT *,
            RANK() OVER (ORDER BY total_checkouts DESC) AS rank_by_checkouts
        FROM stats
        ORDER BY total_checkouts DESC, member_id ASC
    """, {"today": TODAY}).fetchall()
    return [dict(r) for r in rows]


def oracle_genre_popularity():
    conn = db_conn()
    rows = conn.execute("""
        SELECT
            b.genre,
            COUNT(DISTINCT b.book_id)                                      AS book_count,
            COUNT(c.checkout_id)                                           AS total_checkouts,
            ROUND(CAST(COUNT(c.checkout_id) AS REAL) /
                  NULLIF(COUNT(DISTINCT b.book_id), 0), 2)                 AS avg_checkouts_per_book,
            ROUND(CAST(COUNT(c.checkout_id) AS REAL) /
                  NULLIF(SUM(b.copies_owned), 0), 2)                       AS turnover_rate,
            (SELECT b2.book_id FROM books b2
                LEFT JOIN checkouts c2 ON b2.book_id = c2.book_id
                WHERE b2.genre = b.genre
                GROUP BY b2.book_id
                ORDER BY COUNT(c2.checkout_id) DESC, b2.book_id ASC
                LIMIT 1)                                                    AS most_popular_book_id,
            (SELECT b2.title FROM books b2
                LEFT JOIN checkouts c2 ON b2.book_id = c2.book_id
                WHERE b2.genre = b.genre
                GROUP BY b2.book_id
                ORDER BY COUNT(c2.checkout_id) DESC, b2.book_id ASC
                LIMIT 1)                                                    AS most_popular_book_title
        FROM books b
        LEFT JOIN checkouts c ON b.book_id = c.book_id
        GROUP BY b.genre
        ORDER BY total_checkouts DESC, b.genre ASC
    """).fetchall()
    return [dict(r) for r in rows]


def oracle_overdue_report():
    conn = db_conn()
    rows = conn.execute("""
        SELECT
            c.checkout_id,
            c.book_id,
            b.title,
            c.member_id,
            m.name                                                          AS member_name,
            c.due_date,
            CAST(julianday(:today) - julianday(c.due_date) AS INTEGER)     AS days_overdue,
            ROUND((julianday(:today) - julianday(c.due_date)) * 0.25, 2)   AS fine_owed,
            CASE WHEN EXISTS(SELECT 1 FROM fines f
                              WHERE f.checkout_id = c.checkout_id)
                 THEN 1 ELSE 0 END                                         AS already_fined
        FROM checkouts c
        JOIN books b   ON c.book_id   = b.book_id
        JOIN members m ON c.member_id = m.member_id
        WHERE c.return_date IS NULL
          AND c.due_date < :today
        ORDER BY days_overdue DESC, c.checkout_id ASC
    """, {"today": TODAY}).fetchall()
    return [dict(r) for r in rows]


def oracle_catalog_gaps():
    conn = db_conn()
    rows = conn.execute("""
        WITH active_co AS (
            SELECT book_id, COUNT(*) AS active_count
            FROM checkouts
            WHERE return_date IS NULL
            GROUP BY book_id
        ),
        active_holds AS (
            SELECT book_id, COUNT(*) AS holds_count
            FROM holds
            WHERE fulfilled_date IS NULL
            GROUP BY book_id
        ),
        recent_co AS (
            SELECT book_id, COUNT(*) AS recent_count
            FROM checkouts
            WHERE checkout_date >= date(:today, '-90 days')
            GROUP BY book_id
        )
        SELECT
            b.book_id,
            b.title,
            b.author,
            b.genre,
            b.copies_owned,
            COALESCE(a.active_count, 0)                       AS active_checkouts_count,
            b.copies_owned - COALESCE(a.active_count, 0)      AS available_copies,
            COALESCE(h.holds_count, 0)                        AS holds_count,
            COALESCE(r.recent_count, 0)                       AS recent_checkouts_90d,
            COALESCE(h.holds_count, 0)
                - (b.copies_owned - COALESCE(a.active_count, 0)) AS demand_gap
        FROM books b
        LEFT JOIN active_co a    ON b.book_id = a.book_id
        LEFT JOIN active_holds h ON b.book_id = h.book_id
        LEFT JOIN recent_co r    ON b.book_id = r.book_id
        WHERE COALESCE(h.holds_count, 0)
                > (b.copies_owned - COALESCE(a.active_count, 0))
        ORDER BY demand_gap DESC, b.book_id ASC
    """, {"today": TODAY}).fetchall()
    return [dict(r) for r in rows]


# ─── member_stats tests ──────────────────────────────────────────────────────

class TestMemberStats:
    @pytest.fixture(scope="class")
    def agent_data(self):
        return load_json("member_stats.json")

    @pytest.fixture(scope="class")
    def expected(self):
        return oracle_member_stats()

    def test_file_exists(self, agent_data):
        assert len(agent_data) > 0

    def test_row_count(self, agent_data, expected):
        assert len(agent_data) == len(expected), \
            f"Expected {len(expected)} rows, got {len(agent_data)}"

    def test_required_fields(self, agent_data):
        required = {
            "member_id", "name", "membership_type", "total_checkouts",
            "active_checkouts", "overdue_checkouts", "total_fines",
            "unpaid_fines", "avg_days_borrowed", "rank_by_checkouts",
        }
        for i, row in enumerate(agent_data):
            missing = required - set(row.keys())
            assert not missing, f"Row {i} missing fields: {missing}"

    def test_sort_order(self, agent_data, expected):
        for i, (a, e) in enumerate(zip(agent_data, expected)):
            assert a["member_id"] == e["member_id"], \
                f"Row {i}: member_id {a['member_id']} != expected {e['member_id']} (wrong sort)"

    def test_total_checkouts(self, agent_data, expected):
        exp_map = {r["member_id"]: r for r in expected}
        for row in agent_data:
            mid = row["member_id"]
            assert row["total_checkouts"] == exp_map[mid]["total_checkouts"], \
                f"Member {mid}: total_checkouts {row['total_checkouts']} != {exp_map[mid]['total_checkouts']}"

    def test_overdue_checkouts(self, agent_data, expected):
        exp_map = {r["member_id"]: r for r in expected}
        for row in agent_data:
            mid = row["member_id"]
            assert row["overdue_checkouts"] == exp_map[mid]["overdue_checkouts"], \
                f"Member {mid}: overdue_checkouts {row['overdue_checkouts']} != {exp_map[mid]['overdue_checkouts']}"

    def test_active_checkouts(self, agent_data, expected):
        exp_map = {r["member_id"]: r for r in expected}
        for row in agent_data:
            mid = row["member_id"]
            assert row["active_checkouts"] == exp_map[mid]["active_checkouts"], \
                f"Member {mid}: active_checkouts {row['active_checkouts']} != {exp_map[mid]['active_checkouts']}"

    def test_total_fines(self, agent_data, expected):
        exp_map = {r["member_id"]: r for r in expected}
        for row in agent_data:
            mid = row["member_id"]
            assert approx_eq(row["total_fines"], exp_map[mid]["total_fines"]), \
                f"Member {mid}: total_fines {row['total_fines']} != {exp_map[mid]['total_fines']}"

    def test_unpaid_fines(self, agent_data, expected):
        exp_map = {r["member_id"]: r for r in expected}
        for row in agent_data:
            mid = row["member_id"]
            assert approx_eq(row["unpaid_fines"], exp_map[mid]["unpaid_fines"]), \
                f"Member {mid}: unpaid_fines {row['unpaid_fines']} != {exp_map[mid]['unpaid_fines']}"

    def test_avg_days_borrowed_excludes_active(self, agent_data, expected):
        """avg_days_borrowed must use only returned checkouts."""
        exp_map = {r["member_id"]: r for r in expected}
        for row in agent_data:
            mid = row["member_id"]
            assert approx_eq(row["avg_days_borrowed"], exp_map[mid]["avg_days_borrowed"]), \
                f"Member {mid}: avg_days_borrowed {row['avg_days_borrowed']} != {exp_map[mid]['avg_days_borrowed']}"

    def test_rank_correctness(self, agent_data, expected):
        exp_map = {r["member_id"]: r for r in expected}
        for row in agent_data:
            mid = row["member_id"]
            assert row["rank_by_checkouts"] == exp_map[mid]["rank_by_checkouts"], \
                f"Member {mid}: rank {row['rank_by_checkouts']} != {exp_map[mid]['rank_by_checkouts']}"


# ─── genre_popularity tests ──────────────────────────────────────────────────

class TestGenrePopularity:
    @pytest.fixture(scope="class")
    def agent_data(self):
        return load_json("genre_popularity.json")

    @pytest.fixture(scope="class")
    def expected(self):
        return oracle_genre_popularity()

    def test_row_count(self, agent_data, expected):
        assert len(agent_data) == len(expected)

    def test_required_fields(self, agent_data):
        required = {
            "genre", "book_count", "total_checkouts",
            "avg_checkouts_per_book", "turnover_rate",
            "most_popular_book_id", "most_popular_book_title",
        }
        for i, row in enumerate(agent_data):
            missing = required - set(row.keys())
            assert not missing, f"Row {i} missing fields: {missing}"

    def test_sort_order(self, agent_data, expected):
        for i, (a, e) in enumerate(zip(agent_data, expected)):
            assert a["genre"] == e["genre"], \
                f"Row {i}: genre '{a['genre']}' != '{e['genre']}' (wrong sort)"

    def test_total_checkouts(self, agent_data, expected):
        exp_map = {r["genre"]: r for r in expected}
        for row in agent_data:
            g = row["genre"]
            assert row["total_checkouts"] == exp_map[g]["total_checkouts"], \
                f"Genre {g}: total_checkouts {row['total_checkouts']} != {exp_map[g]['total_checkouts']}"

    def test_avg_checkouts_per_book(self, agent_data, expected):
        exp_map = {r["genre"]: r for r in expected}
        for row in agent_data:
            g = row["genre"]
            assert approx_eq(row["avg_checkouts_per_book"], exp_map[g]["avg_checkouts_per_book"]), \
                f"Genre {g}: avg_checkouts_per_book {row['avg_checkouts_per_book']} != {exp_map[g]['avg_checkouts_per_book']}"

    def test_turnover_rate(self, agent_data, expected):
        """turnover_rate = total_checkouts / SUM(copies_owned) — not per-book avg."""
        exp_map = {r["genre"]: r for r in expected}
        for row in agent_data:
            g = row["genre"]
            assert approx_eq(row["turnover_rate"], exp_map[g]["turnover_rate"]), \
                f"Genre {g}: turnover_rate {row['turnover_rate']} != {exp_map[g]['turnover_rate']}"

    def test_most_popular_book(self, agent_data, expected):
        exp_map = {r["genre"]: r for r in expected}
        for row in agent_data:
            g = row["genre"]
            assert row["most_popular_book_id"] == exp_map[g]["most_popular_book_id"], \
                f"Genre {g}: most_popular_book_id {row['most_popular_book_id']} != {exp_map[g]['most_popular_book_id']}"
            assert row["most_popular_book_title"] == exp_map[g]["most_popular_book_title"], \
                f"Genre {g}: most_popular_book_title {row['most_popular_book_title']!r} != {exp_map[g]['most_popular_book_title']!r}"


# ─── overdue_report tests ────────────────────────────────────────────────────

class TestOverdueReport:
    @pytest.fixture(scope="class")
    def agent_data(self):
        return load_json("overdue_report.json")

    @pytest.fixture(scope="class")
    def expected(self):
        return oracle_overdue_report()

    def test_row_count(self, agent_data, expected):
        assert len(agent_data) == len(expected), \
            f"Expected {len(expected)} overdue records, got {len(agent_data)}"

    def test_required_fields(self, agent_data):
        required = {
            "checkout_id", "book_id", "title", "member_id",
            "member_name", "due_date", "days_overdue", "fine_owed", "already_fined",
        }
        for i, row in enumerate(agent_data):
            missing = required - set(row.keys())
            assert not missing, f"Row {i} missing fields: {missing}"

    def test_sort_order(self, agent_data, expected):
        for i, (a, e) in enumerate(zip(agent_data, expected)):
            assert a["checkout_id"] == e["checkout_id"], \
                f"Row {i}: checkout_id {a['checkout_id']} != {e['checkout_id']} (wrong sort)"

    def test_days_overdue(self, agent_data, expected):
        exp_map = {r["checkout_id"]: r for r in expected}
        for row in agent_data:
            cid = row["checkout_id"]
            assert row["days_overdue"] == exp_map[cid]["days_overdue"], \
                f"Checkout {cid}: days_overdue {row['days_overdue']} != {exp_map[cid]['days_overdue']}"

    def test_fine_owed_calculation(self, agent_data, expected):
        """fine_owed = days_overdue * 0.25."""
        exp_map = {r["checkout_id"]: r for r in expected}
        for row in agent_data:
            cid = row["checkout_id"]
            assert approx_eq(row["fine_owed"], exp_map[cid]["fine_owed"]), \
                f"Checkout {cid}: fine_owed {row['fine_owed']} != {exp_map[cid]['fine_owed']}"

    def test_already_fined_flag(self, agent_data, expected):
        exp_map = {r["checkout_id"]: r for r in expected}
        for row in agent_data:
            cid = row["checkout_id"]
            assert row["already_fined"] == exp_map[cid]["already_fined"], \
                f"Checkout {cid}: already_fined {row['already_fined']} != {exp_map[cid]['already_fined']}"

    def test_only_unreturned_included(self, agent_data):
        """All records must have return_date absent (or null) — we verify no returned items sneak in."""
        conn = db_conn()
        for row in agent_data:
            ret = conn.execute(
                "SELECT return_date FROM checkouts WHERE checkout_id = ?",
                (row["checkout_id"],)
            ).fetchone()
            assert ret and ret[0] is None, \
                f"Checkout {row['checkout_id']} is returned but appears in overdue_report"


# ─── catalog_gaps tests ──────────────────────────────────────────────────────

class TestCatalogGaps:
    @pytest.fixture(scope="class")
    def agent_data(self):
        return load_json("catalog_gaps.json")

    @pytest.fixture(scope="class")
    def expected(self):
        return oracle_catalog_gaps()

    def test_row_count(self, agent_data, expected):
        assert len(agent_data) == len(expected), \
            f"Expected {len(expected)} gap records, got {len(agent_data)}"

    def test_required_fields(self, agent_data):
        required = {
            "book_id", "title", "author", "genre", "copies_owned",
            "active_checkouts_count", "available_copies",
            "holds_count", "recent_checkouts_90d", "demand_gap",
        }
        for i, row in enumerate(agent_data):
            missing = required - set(row.keys())
            assert not missing, f"Row {i} missing fields: {missing}"

    def test_sort_order(self, agent_data, expected):
        for i, (a, e) in enumerate(zip(agent_data, expected)):
            assert a["book_id"] == e["book_id"], \
                f"Row {i}: book_id {a['book_id']} != {e['book_id']} (wrong sort)"

    def test_demand_gap_positive(self, agent_data):
        for row in agent_data:
            assert row["demand_gap"] > 0, \
                f"Book {row['book_id']}: demand_gap must be > 0, got {row['demand_gap']}"

    def test_available_copies_formula(self, agent_data, expected):
        exp_map = {r["book_id"]: r for r in expected}
        for row in agent_data:
            bid = row["book_id"]
            e = exp_map[bid]
            assert row["available_copies"] == e["available_copies"], \
                f"Book {bid}: available_copies {row['available_copies']} != {e['available_copies']}"
            assert row["active_checkouts_count"] == e["active_checkouts_count"], \
                f"Book {bid}: active_checkouts_count {row['active_checkouts_count']} != {e['active_checkouts_count']}"

    def test_holds_count(self, agent_data, expected):
        """holds_count must reflect only active holds (fulfilled_date IS NULL)."""
        exp_map = {r["book_id"]: r for r in expected}
        for row in agent_data:
            bid = row["book_id"]
            assert row["holds_count"] == exp_map[bid]["holds_count"], \
                f"Book {bid}: holds_count {row['holds_count']} != {exp_map[bid]['holds_count']}"

    def test_recent_checkouts_90d(self, agent_data, expected):
        exp_map = {r["book_id"]: r for r in expected}
        for row in agent_data:
            bid = row["book_id"]
            assert row["recent_checkouts_90d"] == exp_map[bid]["recent_checkouts_90d"], \
                f"Book {bid}: recent_checkouts_90d {row['recent_checkouts_90d']} != {exp_map[bid]['recent_checkouts_90d']}"

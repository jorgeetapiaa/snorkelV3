#!/usr/bin/env bash
# Oracle solution — queries the DB and writes the 4 required JSON output files.
set -euo pipefail

python3 - << 'EOF'
import sqlite3, json, os

DB = "/app/data/library.db"
OUT = "/app/output"
TODAY = "2024-01-01"
os.makedirs(OUT, exist_ok=True)

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row

def write_json(filename, rows):
    path = os.path.join(OUT, filename)
    with open(path, "w") as f:
        json.dump([dict(r) for r in rows], f, indent=2)
    print(f"Wrote {len(rows)} rows → {path}")

# 1. member_stats.json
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
write_json("member_stats.json", rows)

# 2. genre_popularity.json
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
write_json("genre_popularity.json", rows)

# 3. overdue_report.json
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
        CASE WHEN EXISTS(SELECT 1 FROM fines f WHERE f.checkout_id = c.checkout_id)
             THEN 1 ELSE 0 END                                         AS already_fined
    FROM checkouts c
    JOIN books b   ON c.book_id   = b.book_id
    JOIN members m ON c.member_id = m.member_id
    WHERE c.return_date IS NULL AND c.due_date < :today
    ORDER BY days_overdue DESC, c.checkout_id ASC
""", {"today": TODAY}).fetchall()
write_json("overdue_report.json", rows)

# 4. catalog_gaps.json
rows = conn.execute("""
    WITH active_co AS (
        SELECT book_id, COUNT(*) AS active_count
        FROM checkouts WHERE return_date IS NULL GROUP BY book_id
    ),
    active_holds AS (
        SELECT book_id, COUNT(*) AS holds_count
        FROM holds WHERE fulfilled_date IS NULL GROUP BY book_id
    ),
    recent_co AS (
        SELECT book_id, COUNT(*) AS recent_count
        FROM checkouts WHERE checkout_date >= date(:today, '-90 days') GROUP BY book_id
    )
    SELECT
        b.book_id, b.title, b.author, b.genre, b.copies_owned,
        COALESCE(a.active_count, 0)                       AS active_checkouts_count,
        b.copies_owned - COALESCE(a.active_count, 0)      AS available_copies,
        COALESCE(h.holds_count, 0)                        AS holds_count,
        COALESCE(r.recent_count, 0)                       AS recent_checkouts_90d,
        COALESCE(h.holds_count, 0) -
            (b.copies_owned - COALESCE(a.active_count, 0)) AS demand_gap
    FROM books b
    LEFT JOIN active_co a    ON b.book_id = a.book_id
    LEFT JOIN active_holds h ON b.book_id = h.book_id
    LEFT JOIN recent_co r    ON b.book_id = r.book_id
    WHERE COALESCE(h.holds_count, 0) > (b.copies_owned - COALESCE(a.active_count, 0))
    ORDER BY demand_gap DESC, b.book_id ASC
""", {"today": TODAY}).fetchall()
write_json("catalog_gaps.json", rows)

conn.close()
print("Oracle complete.")
EOF

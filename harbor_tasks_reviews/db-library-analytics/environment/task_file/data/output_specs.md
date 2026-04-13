# Output Specifications

Use `2024-01-01` as today's date for all date-relative calculations.

---

## member_stats.json

One object per member (all 100 members, including those with zero checkouts).

Fields:
- `member_id` integer
- `name` string
- `membership_type` string — `"standard"` or `"premium"`
- `total_checkouts` integer — all checkouts ever (including active)
- `active_checkouts` integer — checkouts where `return_date` is NULL
- `overdue_checkouts` integer — active checkouts where `due_date < 2024-01-01`
- `total_fines` float (2 dp) — sum of all fine amounts linked to this member's checkouts; 0.0 if none
- `unpaid_fines` float (2 dp) — sum of fines where `paid = 0`; 0.0 if none
- `avg_days_borrowed` float (2 dp) — average loan duration in days for returned checkouts only (return_date IS NOT NULL); 0.0 if no returned checkouts
- `rank_by_checkouts` integer — SQL `RANK() OVER (ORDER BY total_checkouts DESC)`. The window orders by `total_checkouts` only — do NOT include `member_id` or any other field in the window's ORDER BY. Members with equal `total_checkouts` receive the same rank; the next rank after a group of N ties skips N-1 values (e.g. three members tied at rank 1 → no ranks 2 or 3, next member is rank 4). The output sort order (`total_checkouts DESC, member_id ASC`) is separate from rank assignment and must not influence it.

Sort: `total_checkouts DESC`, then `member_id ASC`.

---

## genre_popularity.json

One object per genre (all 10 genres).

Fields:
- `genre` string
- `book_count` integer — distinct books in this genre
- `total_checkouts` integer — all checkouts ever for books in this genre
- `avg_checkouts_per_book` float (2 dp) — `total_checkouts / book_count`
- `turnover_rate` float (2 dp) — `total_checkouts / SUM(copies_owned)` where `SUM(copies_owned)` is the sum of the `copies_owned` column across every book in the genre (physical copy count, not title count). Example: a genre with 3 books having `copies_owned` of 5, 3, and 2 has a denominator of 10, not 3. This denominator is different from `book_count`.
- `most_popular_book_id` integer — book with the most checkouts in this genre; lowest `book_id` breaks ties
- `most_popular_book_title` string — title of that book

Sort: `total_checkouts DESC`, then `genre ASC`.

---

## overdue_report.json

One object per currently overdue checkout (`return_date IS NULL AND due_date < 2024-01-01`).

Fields:
- `checkout_id` integer
- `book_id` integer
- `title` string
- `member_id` integer
- `member_name` string
- `due_date` string (`YYYY-MM-DD`)
- `days_overdue` integer — full days the item is past its due date as of today
- `fine_owed` float (2 dp) — accrued fine at $0.25 per day overdue
- `already_fined` integer — `1` if a fine record already exists in the `fines` table for this checkout, else `0`

Sort: `days_overdue DESC`, then `checkout_id ASC`.

---

## catalog_gaps.json

Books where the number of active holds exceeds the number of available copies (`copies_owned - active_checkouts`). Only include books with `demand_gap > 0`.

Fields:
- `book_id` integer
- `title` string
- `author` string
- `genre` string
- `copies_owned` integer
- `active_checkouts_count` integer — checkouts where `return_date IS NULL`
- `available_copies` integer — `copies_owned - active_checkouts_count`
- `holds_count` integer — holds where `fulfilled_date IS NULL`
- `recent_checkouts_90d` integer — checkouts with `checkout_date >= date('2024-01-01', '-90 days')`
- `demand_gap` integer — `holds_count - available_copies` (only rows where this > 0)

Sort: `demand_gap DESC`, then `book_id ASC`.

# Activity export from a flaky paginated API

We're wiring a one-off Java CLI that hits a local Express-style API, normalizes user/activity JSON, drops it into SQLite, and writes a small CSV. Keep everything in /app/ExportActivityCsv.java.

CI builds it with gson + sqlite-jdbc + slf4j on the classpath. Compile: javac -cp /usr/share/java/gson.jar:/usr/share/java/sqlite-jdbc.jar:/usr/share/java/slf4j-api.jar:/usr/share/java/slf4j-nop.jar /app/ExportActivityCsv.java. Run: java -cp /app:/usr/share/java/gson.jar:/usr/share/java/sqlite-jdbc.jar:/usr/share/java/slf4j-api.jar:/usr/share/java/slf4j-nop.jar ExportActivityCsv.

Base URL is http://127.0.0.1:5000 unless API_BASE_URL overrides it. Pull GET /api/activities?page=N (page numbers start at 1) until you've covered total_pages. Duplicate ids across pages should become one user with activities merged.

Response shape:

    {
      "users": [
        {
          "id": "<string>",
          "name": "<string|null>",
          "active": <boolean>,
          "activities": [
            { "type": "<string>", "timestamp": "<string>" }
          ]
        }
      ],
      "page": <number>,
      "total_pages": <number>
    }

Milestone 1. Ship /app/ExportActivityCsv.java, respect API_BASE_URL, and prove connectivity with at least one successful request to the activities endpoint.

Milestone 2. Page through everything, merge users by id, retry 429 / 5xx on a given page, and skip broken user rows instead of dying. A user record is broken if any field has an unexpected type -- for instance, activities should always be an array. Create /app/output if needed and write /app/output/user_activity.csv with columns user_id, user_name, login_count, page_view_count, download_count, logout_count (one row per user where active is true, counts from merged activities).

Milestone 3. Add /app/data/etl.db: all deduped users (including inactive) in the users table (user_id TEXT PK, user_name TEXT NOT NULL, active INTEGER NOT NULL) and allowed activities only in the activities table (id INTEGER PK AUTOINCREMENT, user_id TEXT NOT NULL, activity_type TEXT NOT NULL, timestamp TEXT). Only persist login, page_view, download, logout; drop the rest for storage and counting. Final CSV path stays /app/output/user_activity.csv, active users only, and the four count columns must line up with aggregates over what you actually stored. Bad JSON for a page: exit non-zero and stderr must mention malformed JSON or invalid JSON. Give up non-zero if something keeps failing and stderr should include a failure word plus something like an HTTP code or "transient" / "status" so it's obvious what broke.

CSV: header user_id,user_name,login_count,page_view_count,download_count,logout_count in that order; UTF-8; Unix newlines; escaped fields when needed; integer counts with no decoration; sort by total events descending, then user_name ascending, then user_id ascending; empty string for null names; trim-free fields; single trailing newline at EOF. Tests may wipe /app/output between runs.

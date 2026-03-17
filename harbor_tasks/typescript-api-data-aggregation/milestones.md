1. Implement the working pipeline: fetch all pages (with retry for transient errors), skip malformed user records, filter active users, merge and deduplicate across pages, count activities (ignoring unknown types), sort correctly, handle edge cases (empty names, UTF-8), and write output JSON. Honor API_BASE_URL.

2. Add clear failure handling: exit with non-zero and print to stderr when the API returns malformed JSON (include "malformed JSON" or "invalid JSON") or when requests keep failing with persistent transient or non-transient errors (include an error word and HTTP/transient context).

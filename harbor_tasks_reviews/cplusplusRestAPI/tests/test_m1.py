import requests

BASE = "http://localhost:8080"
TOKEN = "Bearer secret-token-2024"
AUTH = {"Authorization": TOKEN}


def _create_book(**kwargs):
    defaults = {"title": "Test Book", "author": "Test Author", "year": 2024, "genre": "Fiction"}
    defaults.update(kwargs)
    r = requests.post(f"{BASE}/books", json=defaults, headers=AUTH)
    return r


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

def test_health_returns_200():
    """GET /health must return HTTP 200."""
    r = requests.get(f"{BASE}/health")
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"


def test_health_response_schema():
    """GET /health body must contain {\"status\": \"ok\"}."""
    r = requests.get(f"{BASE}/health")
    data = r.json()
    assert "status" in data, "Missing 'status' key"
    assert data["status"] == "ok", f"Expected 'ok', got {data['status']}"


def test_health_no_auth_required():
    """GET /health must be accessible without an Authorization header."""
    r = requests.get(f"{BASE}/health")
    assert r.status_code == 200, "Health endpoint should not require auth"


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

def test_get_books_no_auth_returns_401():
    """GET /books without any Authorization header must return 401."""
    r = requests.get(f"{BASE}/books")
    assert r.status_code == 401, f"Expected 401, got {r.status_code}"


def test_get_books_no_auth_error_message():
    """GET /books without auth must return {\"error\": \"Unauthorized\"}."""
    r = requests.get(f"{BASE}/books")
    data = r.json()
    assert "error" in data, "Missing 'error' key in 401 response"
    assert data["error"] == "Unauthorized", f"Expected 'Unauthorized', got {data['error']!r}"


def test_get_books_wrong_token_returns_401():
    """GET /books with an incorrect Bearer token must return 401."""
    r = requests.get(f"{BASE}/books", headers={"Authorization": "Bearer wrong-token"})
    assert r.status_code == 401, f"Expected 401 for wrong token, got {r.status_code}"


def test_get_books_wrong_token_error_message():
    """GET /books with a wrong token must return error value 'Unauthorized'."""
    r = requests.get(f"{BASE}/books", headers={"Authorization": "Bearer wrong-token"})
    data = r.json()
    assert data.get("error") == "Unauthorized", f"Expected 'Unauthorized', got {data.get('error')!r}"


def test_get_books_missing_bearer_prefix_returns_401():
    """GET /books with a raw token (no 'Bearer ' prefix) must return 401."""
    r = requests.get(f"{BASE}/books", headers={"Authorization": "secret-token-2024"})
    assert r.status_code == 401, f"Expected 401 without 'Bearer ' prefix, got {r.status_code}"


def test_post_books_no_auth_returns_401():
    """POST /books without an Authorization header must return 401."""
    r = requests.post(f"{BASE}/books", json={"title": "X", "author": "Y", "year": 2000, "genre": "Z"})
    assert r.status_code == 401, f"Expected 401, got {r.status_code}"


def test_post_books_no_auth_error_message():
    """POST /books without auth must return {\"error\": \"Unauthorized\"}."""
    r = requests.post(f"{BASE}/books", json={"title": "X", "author": "Y", "year": 2000, "genre": "Z"})
    data = r.json()
    assert data.get("error") == "Unauthorized", f"Expected 'Unauthorized', got {data.get('error')!r}"


# ---------------------------------------------------------------------------
# GET /books
# ---------------------------------------------------------------------------

def test_get_books_returns_200():
    """GET /books with valid auth must return HTTP 200."""
    r = requests.get(f"{BASE}/books", headers=AUTH)
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"


def test_get_books_returns_list():
    """GET /books must return a JSON array."""
    r = requests.get(f"{BASE}/books", headers=AUTH)
    assert isinstance(r.json(), list), "GET /books should return a JSON array"


# ---------------------------------------------------------------------------
# POST /books
# ---------------------------------------------------------------------------

def test_post_books_returns_201():
    """POST /books with valid data must return HTTP 201."""
    r = _create_book()
    assert r.status_code == 201, f"Expected 201, got {r.status_code}"


def test_post_books_response_has_id():
    """POST /books response must contain an 'id' field."""
    r = _create_book()
    assert "id" in r.json(), "Created book missing 'id'"


def test_post_books_id_is_integer():
    """POST /books 'id' field must be an integer."""
    r = _create_book()
    assert isinstance(r.json()["id"], int), "'id' must be an integer"


def test_post_books_id_starts_from_1():
    """POST /books auto-incremented id must be >= 1."""
    r = _create_book()
    assert r.json()["id"] >= 1, "id must be >= 1"


def test_post_books_id_auto_increments():
    """POST /books must produce strictly increasing ids across successive calls."""
    r1 = _create_book(title="Book One")
    r2 = _create_book(title="Book Two")
    assert r2.json()["id"] > r1.json()["id"], "id must auto-increment"


def test_post_books_response_has_title():
    """POST /books response must echo back the submitted title."""
    r = _create_book(title="Specific Title")
    assert r.json()["title"] == "Specific Title", "title field mismatch"


def test_post_books_response_has_author():
    """POST /books response must echo back the submitted author."""
    r = _create_book(author="Specific Author")
    assert r.json()["author"] == "Specific Author", "author field mismatch"


def test_post_books_response_has_year():
    """POST /books response must echo back the submitted year."""
    r = _create_book(year=1999)
    assert r.json()["year"] == 1999, "year field mismatch"


def test_post_books_response_has_genre():
    """POST /books response must echo back the submitted genre."""
    r = _create_book(genre="Mystery")
    assert r.json()["genre"] == "Mystery", "genre field mismatch"


def test_post_books_missing_title_returns_400():
    """POST /books without a title field must return 400."""
    r = requests.post(f"{BASE}/books", json={"author": "A", "year": 2000, "genre": "G"}, headers=AUTH)
    assert r.status_code == 400, f"Expected 400 for missing title, got {r.status_code}"


def test_post_books_missing_author_returns_400():
    """POST /books without an author field must return 400."""
    r = requests.post(f"{BASE}/books", json={"title": "T", "year": 2000, "genre": "G"}, headers=AUTH)
    assert r.status_code == 400, f"Expected 400 for missing author, got {r.status_code}"


def test_post_books_missing_year_returns_400():
    """POST /books without a year field must return 400."""
    r = requests.post(f"{BASE}/books", json={"title": "T", "author": "A", "genre": "G"}, headers=AUTH)
    assert r.status_code == 400, f"Expected 400 for missing year, got {r.status_code}"


def test_post_books_missing_genre_returns_400():
    """POST /books without a genre field must return 400."""
    r = requests.post(f"{BASE}/books", json={"title": "T", "author": "A", "year": 2000}, headers=AUTH)
    assert r.status_code == 400, f"Expected 400 for missing genre, got {r.status_code}"


def test_post_books_missing_fields_error_key():
    """POST /books with missing fields must return an 'error' key in the response body."""
    r = requests.post(f"{BASE}/books", json={"title": "Only Title"}, headers=AUTH)
    assert "error" in r.json(), "400 response missing 'error' key"


def test_post_books_missing_fields_error_message():
    """POST /books with missing fields must return {\"error\": \"Missing required fields\"}."""
    r = requests.post(f"{BASE}/books", json={"title": "Only Title"}, headers=AUTH)
    data = r.json()
    assert data.get("error") == "Missing required fields", \
        f"Expected 'Missing required fields', got {data.get('error')!r}"


def test_created_book_appears_in_list():
    """A book created via POST /books must appear in the GET /books list."""
    r = _create_book(title="Unique List Check Book XQZQ")
    pid = r.json()["id"]
    listed = [b["id"] for b in requests.get(f"{BASE}/books", headers=AUTH).json()]
    assert pid in listed, f"Created book id={pid} not found in GET /books"


def test_server_binary_exists():
    """The compiled server binary must exist at /app/server."""
    from pathlib import Path
    assert Path("/app/server").exists(), "/app/server binary not found"


def test_start_script_exists():
    """The launch wrapper must exist at /app/start.sh."""
    from pathlib import Path
    assert Path("/app/start.sh").exists(), "/app/start.sh not found"


# ---------------------------------------------------------------------------
# Year range validation
# ---------------------------------------------------------------------------

def test_post_books_year_too_small_returns_400():
    """POST /books with year < 1000 must return 400."""
    r = requests.post(f"{BASE}/books",
                      json={"title": "T", "author": "A", "year": 999, "genre": "G"},
                      headers=AUTH)
    assert r.status_code == 400, f"Expected 400 for year=999, got {r.status_code}"


def test_post_books_year_too_large_returns_400():
    """POST /books with year > 2100 must return 400."""
    r = requests.post(f"{BASE}/books",
                      json={"title": "T", "author": "A", "year": 2101, "genre": "G"},
                      headers=AUTH)
    assert r.status_code == 400, f"Expected 400 for year=2101, got {r.status_code}"


def test_post_books_invalid_year_error_message():
    """POST /books with year out of valid range must return {\"error\": \"Invalid year\"}."""
    r = requests.post(f"{BASE}/books",
                      json={"title": "T", "author": "A", "year": 0, "genre": "G"},
                      headers=AUTH)
    data = r.json()
    assert data.get("error") == "Invalid year", \
        f"Expected 'Invalid year', got {data.get('error')!r}"


# ---------------------------------------------------------------------------
# X-Total-Count header
# ---------------------------------------------------------------------------

def test_get_books_has_x_total_count_header():
    """GET /books must always include an X-Total-Count response header."""
    r = requests.get(f"{BASE}/books", headers=AUTH)
    assert "X-Total-Count" in r.headers, \
        f"GET /books missing X-Total-Count header. Headers: {dict(r.headers)}"


def test_get_books_x_total_count_is_integer():
    """X-Total-Count header value must be a non-negative integer string."""
    r = requests.get(f"{BASE}/books", headers=AUTH)
    val = r.headers.get("X-Total-Count", "")
    assert val.isdigit(), f"X-Total-Count must be a numeric string, got {val!r}"

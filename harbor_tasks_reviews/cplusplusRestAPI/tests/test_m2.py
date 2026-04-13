import requests

BASE = "http://localhost:8080"
TOKEN = "Bearer secret-token-2024"
AUTH = {"Authorization": TOKEN}


def _create_book(**kwargs):
    defaults = {"title": "Test Book", "author": "Test Author", "year": 2024, "genre": "Fiction"}
    defaults.update(kwargs)
    r = requests.post(f"{BASE}/books", json=defaults, headers=AUTH)
    assert r.status_code == 201, f"Setup: book creation failed: {r.status_code} {r.text}"
    return r.json()


# ---------------------------------------------------------------------------
# GET /books/{id}
# ---------------------------------------------------------------------------

def test_get_book_by_id_returns_200():
    """GET /books/{id} for an existing book must return HTTP 200."""
    book = _create_book()
    r = requests.get(f"{BASE}/books/{book['id']}", headers=AUTH)
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"


def test_get_book_by_id_schema():
    """GET /books/{id} response must include all five book fields."""
    book = _create_book(title="Schema Check", author="Auth Check", year=2010, genre="Drama")
    r = requests.get(f"{BASE}/books/{book['id']}", headers=AUTH)
    data = r.json()
    for field in ("id", "title", "author", "year", "genre"):
        assert field in data, f"Missing field '{field}' in book detail"


def test_get_book_by_id_correct_data():
    """GET /books/{id} must return exactly the data that was posted."""
    book = _create_book(title="Exact Match Book", author="Exact Author", year=2015, genre="Thriller")
    r = requests.get(f"{BASE}/books/{book['id']}", headers=AUTH)
    data = r.json()
    assert data["title"] == "Exact Match Book"
    assert data["author"] == "Exact Author"
    assert data["year"] == 2015
    assert data["genre"] == "Thriller"


def test_get_book_nonexistent_returns_404():
    """GET /books/{id} for a non-existent id must return HTTP 404."""
    r = requests.get(f"{BASE}/books/999999", headers=AUTH)
    assert r.status_code == 404, f"Expected 404, got {r.status_code}"


def test_get_book_404_error_message():
    """GET /books/{id} for a missing book must return {\"error\": \"Book not found\"}."""
    r = requests.get(f"{BASE}/books/999998", headers=AUTH)
    data = r.json()
    assert "error" in data, "404 response missing 'error' key"
    assert data["error"] == "Book not found", \
        f"Expected 'Book not found', got {data['error']!r}"


def test_get_book_no_auth_returns_401():
    """GET /books/{id} without an Authorization header must return 401."""
    book = _create_book()
    r = requests.get(f"{BASE}/books/{book['id']}")
    assert r.status_code == 401, f"Expected 401, got {r.status_code}"


def test_get_book_no_auth_error_message():
    """GET /books/{id} without auth must return {\"error\": \"Unauthorized\"}."""
    book = _create_book()
    r = requests.get(f"{BASE}/books/{book['id']}")
    data = r.json()
    assert data.get("error") == "Unauthorized", \
        f"Expected 'Unauthorized', got {data.get('error')!r}"


# ---------------------------------------------------------------------------
# PUT /books/{id}
# ---------------------------------------------------------------------------

def test_put_book_returns_200():
    """PUT /books/{id} with valid data must return HTTP 200."""
    book = _create_book()
    r = requests.put(f"{BASE}/books/{book['id']}", headers=AUTH,
                     json={"title": "Updated", "author": "Updated Auth", "year": 2020, "genre": "Drama"})
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"


def test_put_book_updates_fields():
    """PUT /books/{id} must replace all fields and the change must be visible via GET."""
    book = _create_book(title="Before Update", year=2000)
    requests.put(f"{BASE}/books/{book['id']}", headers=AUTH,
                 json={"title": "After Update", "author": "New Auth", "year": 2025, "genre": "Comedy"})
    r = requests.get(f"{BASE}/books/{book['id']}", headers=AUTH)
    data = r.json()
    assert data["title"] == "After Update"
    assert data["year"] == 2025
    assert data["genre"] == "Comedy"


def test_put_book_response_has_correct_schema():
    """PUT /books/{id} response must include all five book fields."""
    book = _create_book()
    r = requests.put(f"{BASE}/books/{book['id']}", headers=AUTH,
                     json={"title": "T", "author": "A", "year": 2001, "genre": "G"})
    data = r.json()
    for field in ("id", "title", "author", "year", "genre"):
        assert field in data, f"PUT response missing field '{field}'"


def test_put_book_id_unchanged():
    """PUT /books/{id} must not change the book's id."""
    book = _create_book()
    original_id = book["id"]
    r = requests.put(f"{BASE}/books/{original_id}", headers=AUTH,
                     json={"title": "New", "author": "Au", "year": 2022, "genre": "Sci-Fi"})
    assert r.json()["id"] == original_id, "id must not change on PUT"


def test_put_book_nonexistent_returns_404():
    """PUT /books/{id} for a non-existent id must return HTTP 404."""
    r = requests.put(f"{BASE}/books/999997", headers=AUTH,
                     json={"title": "T", "author": "A", "year": 2000, "genre": "G"})
    assert r.status_code == 404, f"Expected 404, got {r.status_code}"


def test_put_book_nonexistent_error_message():
    """PUT /books/{id} for a missing book must return {\"error\": \"Book not found\"}."""
    r = requests.put(f"{BASE}/books/999997", headers=AUTH,
                     json={"title": "T", "author": "A", "year": 2000, "genre": "G"})
    data = r.json()
    assert data.get("error") == "Book not found", \
        f"Expected 'Book not found', got {data.get('error')!r}"


def test_put_book_missing_fields_returns_400():
    """PUT /books/{id} with missing required fields must return 400."""
    book = _create_book()
    r = requests.put(f"{BASE}/books/{book['id']}", headers=AUTH, json={"title": "Only Title"})
    assert r.status_code == 400, f"Expected 400 for missing fields, got {r.status_code}"


def test_put_book_missing_fields_error_message():
    """PUT /books/{id} with missing fields must return {\"error\": \"Missing required fields\"}."""
    book = _create_book()
    r = requests.put(f"{BASE}/books/{book['id']}", headers=AUTH, json={"title": "Only Title"})
    data = r.json()
    assert data.get("error") == "Missing required fields", \
        f"Expected 'Missing required fields', got {data.get('error')!r}"


def test_put_book_no_auth_returns_401():
    """PUT /books/{id} without an Authorization header must return 401."""
    book = _create_book()
    r = requests.put(f"{BASE}/books/{book['id']}",
                     json={"title": "T", "author": "A", "year": 2000, "genre": "G"})
    assert r.status_code == 401, f"Expected 401, got {r.status_code}"


def test_put_book_no_auth_error_message():
    """PUT /books/{id} without auth must return {\"error\": \"Unauthorized\"}."""
    book = _create_book()
    r = requests.put(f"{BASE}/books/{book['id']}",
                     json={"title": "T", "author": "A", "year": 2000, "genre": "G"})
    data = r.json()
    assert data.get("error") == "Unauthorized", \
        f"Expected 'Unauthorized', got {data.get('error')!r}"


# ---------------------------------------------------------------------------
# DELETE /books/{id}
# ---------------------------------------------------------------------------

def test_delete_book_returns_200():
    """DELETE /books/{id} for an existing book must return HTTP 200."""
    book = _create_book()
    r = requests.delete(f"{BASE}/books/{book['id']}", headers=AUTH)
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"


def test_delete_book_response_has_message():
    """DELETE /books/{id} response must contain a 'message' key."""
    book = _create_book()
    r = requests.delete(f"{BASE}/books/{book['id']}", headers=AUTH)
    assert "message" in r.json(), "Delete response missing 'message' key"


def test_delete_book_message_value():
    """DELETE /books/{id} must return {\"message\": \"Book deleted\"}."""
    book = _create_book()
    r = requests.delete(f"{BASE}/books/{book['id']}", headers=AUTH)
    data = r.json()
    assert data.get("message") == "Book deleted", \
        f"Expected 'Book deleted', got {data.get('message')!r}"


def test_delete_book_removes_it():
    """After DELETE /books/{id} a subsequent GET must return 404."""
    book = _create_book()
    requests.delete(f"{BASE}/books/{book['id']}", headers=AUTH)
    r = requests.get(f"{BASE}/books/{book['id']}", headers=AUTH)
    assert r.status_code == 404, "Book should not exist after deletion"


def test_delete_book_nonexistent_returns_404():
    """DELETE /books/{id} for a non-existent id must return HTTP 404."""
    r = requests.delete(f"{BASE}/books/999996", headers=AUTH)
    assert r.status_code == 404, f"Expected 404, got {r.status_code}"


def test_delete_book_nonexistent_error_message():
    """DELETE /books/{id} for a missing book must return {\"error\": \"Book not found\"}."""
    r = requests.delete(f"{BASE}/books/999996", headers=AUTH)
    data = r.json()
    assert data.get("error") == "Book not found", \
        f"Expected 'Book not found', got {data.get('error')!r}"


def test_delete_book_no_auth_returns_401():
    """DELETE /books/{id} without an Authorization header must return 401."""
    book = _create_book()
    r = requests.delete(f"{BASE}/books/{book['id']}")
    assert r.status_code == 401, f"Expected 401, got {r.status_code}"


def test_delete_book_no_auth_error_message():
    """DELETE /books/{id} without auth must return {\"error\": \"Unauthorized\"}."""
    book = _create_book()
    r = requests.delete(f"{BASE}/books/{book['id']}")
    data = r.json()
    assert data.get("error") == "Unauthorized", \
        f"Expected 'Unauthorized', got {data.get('error')!r}"


def test_deleted_book_not_in_list():
    """A deleted book must no longer appear in GET /books."""
    book = _create_book(title="To Be Deleted From List XQZQ2")
    requests.delete(f"{BASE}/books/{book['id']}", headers=AUTH)
    listed_ids = [b["id"] for b in requests.get(f"{BASE}/books", headers=AUTH).json()]
    assert book["id"] not in listed_ids, "Deleted book still in list"


# ---------------------------------------------------------------------------
# Genre filter
# ---------------------------------------------------------------------------

def test_genre_filter_returns_only_matching():
    """GET /books?genre=X must return only books whose genre equals X."""
    unique_genre = "TestGenreXQZQ99"
    b1 = _create_book(genre=unique_genre)
    _create_book(genre="OtherGenre")
    r = requests.get(f"{BASE}/books?genre={unique_genre}", headers=AUTH)
    results = r.json()
    assert all(b["genre"] == unique_genre for b in results), \
        f"Non-matching books returned: {results}"
    ids = [b["id"] for b in results]
    assert b1["id"] in ids, "Matching book not in filtered results"


def test_genre_filter_returns_200():
    """GET /books?genre=X must return HTTP 200."""
    r = requests.get(f"{BASE}/books?genre=Fiction", headers=AUTH)
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"


def test_genre_filter_returns_list():
    """GET /books?genre=X must return a JSON array."""
    r = requests.get(f"{BASE}/books?genre=Fiction", headers=AUTH)
    assert isinstance(r.json(), list), "Genre filter should return a list"


def test_genre_filter_case_sensitive():
    """GET /books?genre= matching must be case-sensitive."""
    unique_tag = "CaseSensitiveGenreXQZQ"
    _create_book(genre=unique_tag)
    r_exact = requests.get(f"{BASE}/books?genre={unique_tag}", headers=AUTH)
    assert len(r_exact.json()) > 0, "Exact case filter should return results"
    r_lower = requests.get(f"{BASE}/books?genre={unique_tag.lower()}", headers=AUTH)
    assert all(b["genre"] != unique_tag for b in r_lower.json()), \
        "Genre filter should be case-sensitive"


# ---------------------------------------------------------------------------
# Year validation on PUT
# ---------------------------------------------------------------------------

def test_put_book_year_invalid_returns_400():
    """PUT /books/{id} with year > 2100 must return 400 with {\"error\": \"Invalid year\"}."""
    book = _create_book()
    r = requests.put(f"{BASE}/books/{book['id']}", headers=AUTH,
                     json={"title": "T", "author": "A", "year": 3000, "genre": "G"})
    assert r.status_code == 400, f"Expected 400 for invalid year, got {r.status_code}"
    assert r.json().get("error") == "Invalid year", \
        f"Expected 'Invalid year', got {r.json().get('error')!r}"


# ---------------------------------------------------------------------------
# PATCH /books/{id}
# ---------------------------------------------------------------------------

def test_patch_book_returns_200():
    """PATCH /books/{id} with partial data must return HTTP 200."""
    book = _create_book(title="OriginalTitle", author="OriginalAuthor", year=2000, genre="Fiction")
    r = requests.patch(f"{BASE}/books/{book['id']}", headers=AUTH, json={"title": "PatchedTitle"})
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"


def test_patch_book_updates_only_provided_fields():
    """PATCH /books/{id} must only change the supplied fields; others remain unchanged."""
    book = _create_book(title="PartialPatch", author="PatchAuthor", year=2005, genre="Drama")
    requests.patch(f"{BASE}/books/{book['id']}", headers=AUTH, json={"title": "NewPatchTitle"})
    r = requests.get(f"{BASE}/books/{book['id']}", headers=AUTH)
    data = r.json()
    assert data["title"] == "NewPatchTitle", "title should have been updated"
    assert data["author"] == "PatchAuthor", "author should be unchanged"
    assert data["year"] == 2005, "year should be unchanged"
    assert data["genre"] == "Drama", "genre should be unchanged"


def test_patch_book_response_has_correct_schema():
    """PATCH /books/{id} response must include all five book fields."""
    book = _create_book()
    r = requests.patch(f"{BASE}/books/{book['id']}", headers=AUTH, json={"genre": "PatchedGenre"})
    data = r.json()
    for field in ("id", "title", "author", "year", "genre"):
        assert field in data, f"PATCH response missing field '{field}'"


def test_patch_book_id_unchanged():
    """PATCH /books/{id} must not change the book's id."""
    book = _create_book()
    original_id = book["id"]
    r = requests.patch(f"{BASE}/books/{original_id}", headers=AUTH, json={"author": "NewPatchAuthor"})
    assert r.json()["id"] == original_id, "id must not change on PATCH"


def test_patch_book_nonexistent_returns_404():
    """PATCH /books/{id} for a non-existent id must return HTTP 404."""
    r = requests.patch(f"{BASE}/books/999995", headers=AUTH, json={"title": "X"})
    assert r.status_code == 404, f"Expected 404, got {r.status_code}"


def test_patch_book_nonexistent_error_message():
    """PATCH /books/{id} for a missing book must return {\"error\": \"Book not found\"}."""
    r = requests.patch(f"{BASE}/books/999994", headers=AUTH, json={"title": "X"})
    data = r.json()
    assert data.get("error") == "Book not found", \
        f"Expected 'Book not found', got {data.get('error')!r}"


def test_patch_book_no_auth_returns_401():
    """PATCH /books/{id} without an Authorization header must return 401."""
    book = _create_book()
    r = requests.patch(f"{BASE}/books/{book['id']}", json={"title": "X"})
    assert r.status_code == 401, f"Expected 401, got {r.status_code}"


def test_patch_book_no_auth_error_message():
    """PATCH /books/{id} without auth must return {\"error\": \"Unauthorized\"}."""
    book = _create_book()
    r = requests.patch(f"{BASE}/books/{book['id']}", json={"title": "X"})
    data = r.json()
    assert data.get("error") == "Unauthorized", \
        f"Expected 'Unauthorized', got {data.get('error')!r}"


def test_patch_book_invalid_year_returns_400():
    """PATCH /books/{id} with year < 1000 must return 400 with {\"error\": \"Invalid year\"}."""
    book = _create_book()
    r = requests.patch(f"{BASE}/books/{book['id']}", headers=AUTH, json={"year": 500})
    assert r.status_code == 400, f"Expected 400 for invalid year, got {r.status_code}"
    assert r.json().get("error") == "Invalid year", \
        f"Expected 'Invalid year', got {r.json().get('error')!r}"


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------

def test_get_books_pagination_limit():
    """GET /books?limit=2 must return at most 2 books."""
    for i in range(3):
        _create_book(title=f"PaginationLimitBook{i}")
    r = requests.get(f"{BASE}/books?limit=2", headers=AUTH)
    assert r.status_code == 200
    books = r.json()
    assert len(books) <= 2, f"Expected at most 2 books with ?limit=2, got {len(books)}"


def test_get_books_pagination_page_returns_different_books():
    """GET /books with different ?page values must return different books."""
    unique_genre = "PageTestGenreUNIQ42"
    _create_book(title="PageBook1", genre=unique_genre)
    _create_book(title="PageBook2", genre=unique_genre)
    r1 = requests.get(f"{BASE}/books?genre={unique_genre}&limit=1&page=1", headers=AUTH)
    r2 = requests.get(f"{BASE}/books?genre={unique_genre}&limit=1&page=2", headers=AUTH)
    p1_books = r1.json()
    p2_books = r2.json()
    assert len(p1_books) == 1, f"Page 1 should return exactly 1 book, got {len(p1_books)}"
    assert len(p2_books) == 1, f"Page 2 should return exactly 1 book, got {len(p2_books)}"
    assert p1_books[0]["id"] != p2_books[0]["id"], "Pages should return different books"


def test_get_books_x_total_count_reflects_genre_filter():
    """X-Total-Count must count only books matching the genre filter, not the paginated subset."""
    unique_genre = "XTotalCountCheckUNIQ55"
    _create_book(title="XTC1", genre=unique_genre)
    _create_book(title="XTC2", genre=unique_genre)
    _create_book(title="XTC3", genre="OtherGenreXXXXX")
    r = requests.get(f"{BASE}/books?genre={unique_genre}&limit=1", headers=AUTH)
    assert "X-Total-Count" in r.headers, "GET /books missing X-Total-Count header"
    total = int(r.headers["X-Total-Count"])
    assert total == 2, f"X-Total-Count should be 2 for genre filter (2 books), got {total}"

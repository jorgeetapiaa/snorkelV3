# Milestones

Milestone 1: Set Up Basic REST API. Compile a C++ HTTP server using the Crow framework, serve it on port 8080 with Bearer token authentication on all non-health endpoints, and implement GET /health, GET /books, and POST /books with proper JSON book schema and 400/401 error handling. Year must be 1000–2100 or POST returns 400 with {"error": "Invalid year"}. GET /books must always return an X-Total-Count response header reflecting the total matching book count.

Milestone 2: Implement API Data Retrieval. Add the remaining CRUD endpoints — GET /books/{id}, PUT /books/{id}, DELETE /books/{id}, and PATCH /books/{id} (partial update) — with correct 404/400/401 handling. PUT applies same year validation as POST. PATCH only updates provided fields and returns the full updated book. Extend GET /books to support case-sensitive genre filtering and optional ?page/?limit pagination parameters.

Milestone 3: Add Unit Tests for API. Write a standalone C++ test program at /app/tests/test_books.cpp that tests book data logic in isolation, compiles to /app/tests/run_tests, exits 0, and prints a summary line of the form "X tests passed" covering at least 8 test cases.

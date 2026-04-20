# Pagination rules

- PAGE_SIZE is fixed at 2 logical users per page for full seeded datasets.
- total_pages is 3 when the seed has at least six users, otherwise 1.
- Page indices below 1 clamp to 1; indices above total_pages clamp to total_pages.
- Page 2 appends a deliberately malformed user record for skip-behavior tests.
- Page 3 prepends a duplicate of an existing user id to exercise merge logic.

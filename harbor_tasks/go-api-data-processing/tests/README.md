# Milestone task tests

Each milestone has its own test file with a single pytest **class**:

- `test_m1.py` → `TestMilestone1` (API client: auth, pagination, retries)
- `test_m2.py` → `TestMilestone2` (Parse API JSON and export CSV)
- `test_m3.py` → `TestMilestone3` (Temporal filtering and robust error handling)

**Run all milestones** (default in `test.sh`):

```bash
pytest /tests/test_m1.py /tests/test_m2.py /tests/test_m3.py -rA
```

**Run a single milestone** (e.g. for incremental verification):

```bash
pytest /tests/test_m1.py -rA
pytest /tests/test_m2.py -rA
pytest /tests/test_m3.py -rA
```

When adding a new milestone, add a new file `test_mN.py` with a `TestMilestoneN` class and include it in `test.sh`.

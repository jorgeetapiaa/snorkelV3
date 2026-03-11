# Milestone task tests

Each milestone has its own test file with a single pytest class:

- `test_m1.py` -> `TestMilestone1` (milestone 1: engine and board rules)
- `test_m2.py` -> `TestMilestone2` (milestone 2: SQLite persistence)
- `test_m3.py` -> `TestMilestone3` (milestone 3: interactive API)

Run all milestones (default in `test.sh`):

```bash
pytest /tests/test_m1.py /tests/test_m2.py /tests/test_m3.py -rA
```

Run a single milestone:

```bash
pytest /tests/test_m1.py -rA
pytest /tests/test_m2.py -rA
pytest /tests/test_m3.py -rA
```

When adding a milestone, add `test_mN.py` and include it in `test.sh`.

# Milestone task tests

Each milestone has its own test file with a single pytest class:

- `test_m1.py` -> `TestMilestone1` (board/API skeleton)
- `test_m2.py` -> `TestMilestone2` (rules + database + pinned deps)
- `test_m3.py` -> `TestMilestone3` (full interactive API flow)

Run all milestones:

```bash
pytest /tests/test_m1.py /tests/test_m2.py /tests/test_m3.py -rA
```

Run one milestone:

```bash
pytest /tests/test_m1.py -rA
pytest /tests/test_m2.py -rA
pytest /tests/test_m3.py -rA
```

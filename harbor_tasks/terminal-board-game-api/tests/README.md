# Milestone task tests

Each milestone has its own test file with a single pytest class:

- `test_milestone_1.py` -> `TestMilestone1` (board/API skeleton)
- `test_milestone_2.py` -> `TestMilestone2` (rules + database + pinned deps)
- `test_milestone_3.py` -> `TestMilestone3` (full interactive API flow)

Run all milestones:

```bash
pytest /tests/test_milestone_1.py /tests/test_milestone_2.py /tests/test_milestone_3.py -rA
```

Run one milestone:

```bash
pytest /tests/test_milestone_1.py -rA
pytest /tests/test_milestone_2.py -rA
pytest /tests/test_milestone_3.py -rA
```

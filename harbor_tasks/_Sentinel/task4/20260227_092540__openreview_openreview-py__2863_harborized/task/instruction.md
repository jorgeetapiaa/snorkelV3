# Handle Missing Reviewer/Area Chair Groups for Deleted Previous Submissions in ARR Matching

## Summary

Fix the ARR (ACL Rolling Review) matching setup so that when a resubmission references a previous-cycle submission that was deleted before the deadline, the system gracefully handles the missing Reviewers and Area_Chairs groups instead of crashing.

## Symptoms / Current Behavior

When a submission in a new ARR cycle (e.g., August) references a previous-cycle submission (e.g., June) that was deleted before the submission deadline passed, the matching setup crashes with an error when trying to fetch the previous submission's `Reviewers` and `Area_Chairs` groups.

Specifically:
- In the **area chair matching setup** (`openreview/arr/management/setup_ae_matching.py`), the code fetches the previous cycle's `Area_Chairs` group using a method that raises an exception if the group does not exist, then immediately accesses `.members` on the result — causing an unhandled exception.
- In the **reviewer matching setup** (`openreview/arr/management/setup_reviewer_matching.py`), the code similarly fetches the previous cycle's `Reviewers` and `Area_Chairs` groups using a method that raises on "not found," then accesses `.members` — causing the same crash.

This prevents the entire matching process from completing successfully, blocking reviewer and area chair assignment for all submissions in that cycle.

## Expected Behavior

When a previous-cycle submission has been deleted (and thus its `Reviewers` and `Area_Chairs` groups no longer exist):
- The matching setup should **not crash**. Instead, it should detect that the groups are missing and **skip** the reassignment logic for that particular submission.
- No reviewer or area chair reassignment status edges should be created for submissions whose previous-cycle source was deleted.
- All other submissions' matching and reassignment logic should continue to work correctly.

## Requirements

1. **Area Chair Matching (`setup_ae_matching.py`)**:
   - When fetching the previous submission's Area_Chairs group, use a safe lookup that returns `None` when the group does not exist, rather than raising an exception.
   - If the previous Area_Chairs group is `None`, skip the reassignment processing for that submission (continue to the next one) and log a message.
   - Ensure the "grant readership to previous submissions" step only executes when the previous Area_Chairs group exists.

2. **Reviewer Matching (`setup_reviewer_matching.py`)**:
   - When fetching the previous submission's parent Reviewers group and Area_Chairs group, use a safe lookup that returns `None` when the group does not exist.
   - If the parent Reviewers group is `None`, skip the group membership update step (do not crash on `.members` access).
   - If the submitted Reviewers group is `None`, return early from processing that submission.
   - The `openreview.tools.get_group()` utility function (in `openreview/tools.py`) already provides the safe lookup pattern — it catches `NotFoundError` exceptions and returns `None` instead. Use this function where appropriate.

3. **Behavioral invariant**: For submissions whose previous-cycle source still exists, all existing matching, reassignment, and status-edge logic must continue to work identically.

## Constraints

- Do not modify test files; only modify implementation code.
- The `openreview.tools.get_group()` helper already exists and handles the `NotFoundError` case — prefer using it rather than writing new error-handling logic.

You are inside `/repo`, a prebuilt git dojo with multiple branches, a local submodule, and intentional history traps. Complete the levels in order and record each checkpoint before producing the final commit SHA.

Repository facts:

- Main work happens on branch `main`.
- Tokens must be written to `/repo/dojo/checkpoints.txt` as `LEVEL_X:<full_sha>`. Create the file if missing; one entry per line.
- A local submodule exists at `tools/tooling` pointing to `/submodules/tooling`.
- `/repo/scripts/bisect_check.sh` validates pipeline behavior (exit 0 when the sample sum is 4).

Levels (must be done sequentially):

1. **LEVEL_1 – Branching**  
   Create branch `dojo/branching` from the _oldest_ commit in the repository (`git -C /repo rev-list --max-parents=1 --reverse main | head -n1`). Record `LEVEL_1:<dojo/branching_sha>`.

2. **LEVEL_2 – Merging**  
   Merge `feature/merge-flow` into `main` with an explicit merge commit (`--no-ff`). Record the merge commit SHA as `LEVEL_2:<sha>`; one parent must be the tip of `feature/merge-flow`.

3. **LEVEL_3 – Rebasing**  
   Branch `feature/rebase-clean` was created on an early main commit. Rebase it onto the current `main`, then fast‑forward `main` to include those two commits (no merge commits allowed for this step). The only acceptable values for `LEVEL_3` are the SHAs of the two rebased commits now on `main` with subjects `rebase-clean: guard empty sequences` and `rebase-clean: add length hint` (you may record either one) → record as `LEVEL_3:<sha>`.

4. **LEVEL_4 – Cherry-picking**  
   On branch `bugfix/cherry-pick`, cherry-pick only the commit with message `patch: sanitize path input` onto `main` using `git cherry-pick -x` so the commit body records the source hash (`(cherry picked from commit <hash>)`). Do **not** bring over `note: extra debug noise`. If a conflict occurs, resolve it by keeping the source commit’s version of `/repo/app/pipeline.py` byte-for-byte and preserve the upstream hash note in the final commit body. Record the cherry-picked commit SHA on `main` as `LEVEL_4:<sha>`.

5. **LEVEL_5 – Reverting**  
   `main` contains the first revert of the unsafe flag with subject `Revert "enable unsafe mode"` (this is what re-enabled unsafe mode when later re-reverted). Revert **that specific commit** (e.g., `git -C /repo log --grep 'Revert "enable unsafe mode"' -n1` to find it) using `git revert` so history shows the revert. Your new revert commit must have a subject containing `Revert "Revert "enable unsafe mode"` and leave `/repo/configs/runtime.conf` exactly `unsafe=false` (single line). Record the new revert commit SHA as `LEVEL_5:<sha>`.
   Important: use `git revert` (not a manual commit) so the generated commit body includes `This reverts commit <hash>` referencing the reverted commit.

6. **LEVEL_6 – Bisecting**  
   Branch `bug-hunt/regression` hides the first commit that breaks `/repo/scripts/bisect_check.sh` (good output is sum=4). Identify the first bad commit on that branch (use `/repo/scripts/bisect_check.sh` as a helper) and record its SHA as `LEVEL_6:<sha>`.

7. **LEVEL_7 – Submodules**  
   Update submodule `tools/tooling` to the latest commit available in `/submodules/tooling`, commit that change on `main`, and record the gitlink SHA as `LEVEL_7:<sha>`.

Final answer:

- After all levels are satisfied, write the final `main` HEAD SHA (`git rev-parse main`) to `/app/answer.txt`. The file must contain exactly one line with that SHA.

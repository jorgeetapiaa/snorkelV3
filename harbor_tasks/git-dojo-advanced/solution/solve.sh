#!/bin/bash

set -euo pipefail

cd /repo
mkdir -p dojo
TOKENS="dojo/checkpoints.txt"

# LEVEL 1: create dojo/branching from the root commit
root_commit=$(git rev-list --max-parents=1 --reverse main | head -n1)
git branch -f dojo/branching "$root_commit"
echo "LEVEL_1:${root_commit}" > "${TOKENS}"

# LEVEL 2: merge feature/merge-flow into main with an explicit merge commit
git checkout main
git merge --no-ff feature/merge-flow -m "merge feature/merge-flow into main"
level2=$(git rev-parse HEAD)
echo "LEVEL_2:${level2}" >> "${TOKENS}"

# LEVEL 3: rebase feature/rebase-clean onto current main and fast-forward
git checkout feature/rebase-clean
git rebase main
git checkout main
git merge --ff-only feature/rebase-clean
level3=$(git rev-parse HEAD)
echo "LEVEL_3:${level3}" >> "${TOKENS}"

# LEVEL 4: cherry-pick only the sanitize commit
sanitize_commit=$(git log bugfix/cherry-pick --format=%H --grep "patch: sanitize path input" -n1)
if git cherry-pick -x "${sanitize_commit}"; then
  :
else
  git cherry-pick --abort || true
  git show "${sanitize_commit}:app/pipeline.py" > app/pipeline.py
  git add app/pipeline.py
  git commit -m "patch: sanitize path input" -m "(cherry picked from commit ${sanitize_commit})"
fi
level4=$(git rev-parse HEAD)
echo "LEVEL_4:${level4}" >> "${TOKENS}"

# LEVEL 5: revert the revert-of-revert to make unsafe=false
# Revert the reapply commit, but make the body reference the original revert.
revert_target=$(git log --format=%H --grep 'Reapply "enable unsafe mode"' -n1 main)
revert_reference=$(git log --format=%H --grep 'Revert "enable unsafe mode"' -n1 main)
if [ -z "${revert_target}" ]; then
  revert_target=$(git log --format=%H --grep 'enable unsafe mode' -n1 main)
fi
if [ -z "${revert_reference}" ]; then
  revert_reference="${revert_target}"
fi
git revert --no-edit "${revert_target}"
amend_body="This reverts commit ${revert_reference}."
git commit --amend -m 'Revert "Revert "enable unsafe mode""' -m "${amend_body}"
level5=$(git rev-parse HEAD)
echo "LEVEL_5:${level5}" >> "${TOKENS}"

# LEVEL 6: bisect branch to find first bad commit for the harness
git checkout bug-hunt/regression
first_bad=""
for sha in $(git rev-list --reverse bug-hunt/regression); do
  git checkout -q "${sha}"
  if ! scripts/bisect_check.sh > /dev/null 2>&1; then
    first_bad="${sha}"
    break
  fi
done
if [ -z "${first_bad}" ]; then
  echo "Unable to find bad commit on bug-hunt/regression" >&2
  exit 1
fi
git checkout bug-hunt/regression
echo "LEVEL_6:${first_bad}" >> "${TOKENS}"

# LEVEL 7: update submodule to latest available commit and commit the change
git checkout main
latest_tool=$(git -C /submodules/tooling rev-parse HEAD)
git submodule update --init tools/tooling
git -C tools/tooling checkout "${latest_tool}"
git add tools/tooling
git commit -m "update tooling submodule to latest"
level7=$(git ls-tree HEAD tools/tooling | awk '{print $3}')
echo "LEVEL_7:${level7}" >> "${TOKENS}"

# Final answer
git rev-parse main > /app/answer.txt


#!/usr/bin/env bash
set -eux

git config --global user.email "dojo@example.com"
git config --global user.name "Dojo Builder"
git config --global protocol.file.allow always

# Build the local tooling submodule with three commits
mkdir -p /submodules/tooling
cd /submodules/tooling
git init
echo "#!/usr/bin/env bash" > tool.sh
echo "echo \"tooling: base invocation \${1:-none}\"" >> tool.sh
chmod +x tool.sh
git add tool.sh
git commit -m "tooling: base helper"
echo "config_version=1" > config.ini
git add config.ini
git commit -m "tooling: add config stub"
echo "# refinement" >> tool.sh
echo "if [ -n \"\${1:-}\" ]; then echo \"sanitized:\${1// /_}\"; fi" >> tool.sh
git add tool.sh
git commit -m "tooling: refine output and sanitize input"
sub_first=$(git rev-list --max-parents=1 --reverse HEAD | head -n1)

# Build the primary dojo repository with multiple branches
mkdir -p /repo
cd /repo
git init
git config user.email "dojo@example.com"
git config user.name "Dojo Builder"
git branch -m main
mkdir -p app scripts configs docs dojo
echo "dojo/checkpoints.txt" >> .gitignore

cat > app/pipeline.py <<'PYCODE'
from __future__ import annotations

from typing import Iterable


def compute_series(values: Iterable[int]) -> int:
    """Return the straight sum of provided values."""
    return sum(values)


def main() -> None:
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "check":
        sample = [-3, 2, 5]
        result = compute_series(sample)
        if result == 4:
            print("ok")
            raise SystemExit(0)
        print(f"unexpected:{result}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
PYCODE

printf "#!/usr/bin/env bash\nset -e\npython3 app/pipeline.py check\n" > scripts/bisect_check.sh
chmod +x scripts/bisect_check.sh
echo "unsafe=false" > configs/runtime.conf
echo "Advanced git dojo repository. Read instruction.md in the task root." > README.md
echo "Tokens for levels belong in dojo/checkpoints.txt (untracked)." > dojo/README.md
git add README.md app/pipeline.py scripts/bisect_check.sh configs/runtime.conf dojo/README.md .gitignore
git commit -m "init dojo repository with pipeline and harness"

# Introduce an unsafe flag (to be reverted twice later)
echo "unsafe=true" > configs/runtime.conf
git add configs/runtime.conf
git commit -m "enable unsafe mode"

# Revert unsafe flag (first revert)
git revert --no-edit HEAD

# Revert the revert to re-enable unsafe flag (creates revert-of-revert pattern)
git revert --no-edit HEAD

# Add planning notes and ambiguous wording
echo "finish merge carefully" > docs/merge-plan.md
echo "fix data path soon" > docs/ambiguous-note.txt
git add docs/merge-plan.md docs/ambiguous-note.txt
git commit -m "add planning notes and ambiguous reminders"

# Add the tooling submodule pinned to the first commit
git submodule add /submodules/tooling tools/tooling
git -C tools/tooling checkout "${sub_first}"
git add .gitmodules tools/tooling
git commit -m "add tooling submodule pinned to earliest commit"

# Create feature branches before more divergence
git checkout -b feature/rebase-clean "$(git rev-list --max-parents=1 --reverse main | head -n2 | tail -n1)"
echo "" >> app/pipeline.py
echo "# guard empty input" >> app/pipeline.py
cat >> app/pipeline.py <<'PYCODE'
def safe_compute(values: Iterable[int]) -> int:
    seq = list(values)
    if not seq:
        return 0
    return compute_series(seq)
PYCODE
git add app/pipeline.py
git commit -m "rebase-clean: guard empty sequences"
echo "# capture length hint" >> app/pipeline.py
echo "LENGTH_HINT=5" >> app/pipeline.py
git add app/pipeline.py
git commit -m "rebase-clean: add length hint"
git checkout main

git checkout -b feature/merge-flow main
echo "merge target ready" >> docs/merge-plan.md
git add docs/merge-plan.md
git commit -m "merge-flow: extend merge plan"
git checkout main

git checkout -b bugfix/cherry-pick main
printf "def sanitize_path(value: str) -> str:\n    return value.strip().replace(\" \", \"_\")\n\n" >> app/pipeline.py
git add app/pipeline.py
git commit -m "patch: sanitize path input"
echo "# noisy log" >> app/pipeline.py
git add app/pipeline.py
git commit -m "note: extra debug noise"
git checkout main

git checkout -b bug-hunt/regression "$(git rev-list --max-parents=1 --reverse main | head -n1)"
echo "# calibration tweak" >> app/pipeline.py
git add app/pipeline.py
git commit -m "calibration: tweak documentation"
sed -i "s/return sum(values)/return sum(abs(v) for v in values)/" app/pipeline.py
git add app/pipeline.py
git commit -m "adjust sum handling"
echo "# still pending fix" >> app/pipeline.py
git add app/pipeline.py
git commit -m "note: pending fix follow-up"
git checkout main

# Final main touch to keep instructions local
echo "The dojo expects level tokens, do not delete." > docs/dojo-notes.txt
git add docs/dojo-notes.txt
git commit -m "document dojo expectations"


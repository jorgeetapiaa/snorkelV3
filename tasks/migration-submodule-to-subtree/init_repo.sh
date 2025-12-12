#!/usr/bin/env bash
# This script creates the INITIAL repository state that the agent will receive
# It runs during Docker image build and sets up the starting conditions
#!/usr/bin/env bash
set -euo pipefail

git config --global user.email "setup@example.com"
git config --global user.name "Setup Script"
git config --global protocol.file.allow always

# -----------------------------
# Create clean isolated workspace
# -----------------------------
WORK=/tmp/work
rm -rf "$WORK"
mkdir -p "$WORK/repo"
mkdir -p "$WORK/foo-lib"
mkdir -p "$WORK/utils-lib"

# -----------------------------
# Create foo-lib repository
# -----------------------------
cd "$WORK/foo-lib"
git init -q
git branch -M main

echo "foo lib content" > foo.txt
git add foo.txt
git commit -qm "initial foo commit"

mkdir -p docs
echo "foo docs" > docs/info.txt
git add docs/info.txt
git commit -qm "add docs/info.txt"

echo "more foo features" >> foo.txt
git add foo.txt
git commit -qm "enhance foo library"

# -----------------------------
# Create utils-lib repository
# -----------------------------
cd "$WORK/utils-lib"
git init -q
git branch -M main

echo "#!/bin/bash" > util.sh
echo "echo 'utility script'" >> util.sh
git add util.sh
git commit -qm "initial utils commit"

echo "def helper():" > helper.py
echo "    return True" >> helper.py
git add helper.py
git commit -qm "add python helper"

mkdir -p tests
echo "# test file" > tests/test_util.sh
git add tests/test_util.sh
git commit -qm "add test utilities"

# -----------------------------
# Create main repository
# -----------------------------
cd "$WORK/repo"
git init -q
git branch -M main

echo "# Main Repo" > README.md
git add README.md
git commit -qm "init main repo"

mkdir -p src
echo "main file" > src/main.txt
git add src/main.txt
git commit -qam "add src/main.txt"

mkdir -p config
echo "timeout=30" > config/settings.conf
git add config/settings.conf
git commit -qam "add config/settings.conf"

# -----------------------------
# Add first large file (6MB)
# -----------------------------
dd if=/dev/zero of=data1.bin bs=1M count=6 >/dev/null 2>&1
git add data1.bin
git commit -qam "add large data file"

# -----------------------------
# Add submodules
# -----------------------------
git submodule add ../foo-lib libs/foo >/dev/null 2>&1 || true
git submodule add ../utils-lib vendor/utils >/dev/null 2>&1 || true
git commit -qam "add submodules"

# -----------------------------
# Add second large file (7MB) 
# -----------------------------
dd if=/dev/zero of=backup.bin bs=1M count=7 >/dev/null 2>&1
git add backup.bin
git commit -qam "add backup file"

# -----------------------------
# Feature branch: alpha
# -----------------------------
git checkout -b feature/alpha -q
echo "alpha change" >> src/main.txt
echo "max_connections=100" >> config/settings.conf
git commit -qam "alpha: add connections config"

# Add another change to alpha
echo "alpha feature complete" >> src/main.txt
git commit -qam "alpha: finalize feature"

# -----------------------------
# Feature branch: beta (will conflict)
# -----------------------------
git checkout main -q
git checkout -b feature/beta -q
echo "beta change" >> src/main.txt  # conflicts with alpha
echo "cache_size=256" >> config/settings.conf  # conflicts with alpha
git commit -qam "beta: add caching config"

echo "beta optimization" >> src/main.txt
git commit -qam "beta: optimize performance"

# -----------------------------
# Feature branch: gamma (will also conflict)
# -----------------------------
git checkout main -q
git checkout -b feature/gamma -q
echo "gamma change" >> src/main.txt  # conflicts with alpha and beta
echo "log_level=debug" >> config/settings.conf
git commit -qam "gamma: add logging config"

# Add third large file on gamma (8MB)
dd if=/dev/zero of=cache.bin bs=1M count=8 >/dev/null 2>&1
git add cache.bin
git commit -qam "gamma: add cache file"

# -----------------------------
# Back to main, add more commits
# -----------------------------
git checkout main -q
echo "updated" >> README.md
git commit -qam "update readme"

# Add conflicting change to main that will conflict with all feature branches
echo "main branch update" >> src/main.txt
echo "timeout=60" > config/settings.conf  # overwrites the timeout
git add config/settings.conf
git commit -qam "main: update timeout config"

# -----------------------------
# Copy initial state to workspace
# -----------------------------
rm -rf /workspace/repo /workspace/foo-lib /workspace/utils-lib

cp -r "$WORK/repo" /workspace/repo
cp -r "$WORK/foo-lib" /workspace/foo-lib
cp -r "$WORK/utils-lib" /workspace/utils-lib

echo "Complex repository state created at /workspace/repo"
echo "- Two submodules: libs/foo and vendor/utils"
echo "- Three large files: data1.bin (6MB), backup.bin (7MB), cache.bin (8MB)"
echo "- Three feature branches with overlapping conflicts"
echo "Submodule sources available at:"
echo "  /workspace/foo-lib"
echo "  /workspace/utils-lib"

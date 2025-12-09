#!/usr/bin/env bash
set -euo pipefail

echo "[SETUP] Creating initial Git repository with submodules..."

cd /workspace

# Clean any existing state to ensure idempotent setup
echo "[SETUP] Cleaning previous state..."
rm -rf .git remotes component-a component-b README.md .gitmodules

# Configure git globally
git config --global user.name "Test User"
git config --global user.email "test@example.com"
git config --global init.defaultBranch main
git config --global --add safe.directory /workspace
git config --global protocol.file.allow always

# Initialize main repository
git init
echo "# Main Repository" > README.md
git add README.md
git commit -m "Initial commit"

# Create bare repositories for the two components
mkdir -p remotes
git init --bare remotes/component-a.git
git init --bare remotes/component-b.git

# Create Component A with history and tags
TEMP_A=$(mktemp -d)
cd "$TEMP_A"
git init
git config user.name "Test User"
git config user.email "test@example.com"

echo "# Component A" > README.md
mkdir -p src
echo '{"name": "component-a", "version": "1.0.0"}' > src/config.json
git add .
git commit -m "Initial component A commit"
git tag v1.0

echo "console.log('Component A v1.1');" > src/index.js
git add .
git commit -m "Add index.js to component A"
git tag v1.1

echo "// Updated" >> src/index.js
git add .
git commit -m "Update component A"
git tag v1.2

git push /workspace/remotes/component-a.git main --tags

# Create Component B with history and tags
TEMP_B=$(mktemp -d)
cd "$TEMP_B"
git init
git config user.name "Test User"
git config user.email "test@example.com"

echo "# Component B" > README.md
mkdir -p lib
echo '{"name": "component-b", "version": "2.0.0"}' > lib/package.json
git add .
git commit -m "Initial component B commit"
git tag v2.0

echo "export default 'component-b';" > lib/index.js
git add .
git commit -m "Add index.js to component B"
git tag v2.1

git push /workspace/remotes/component-b.git main --tags

# Add submodules to main repository
cd /workspace
git submodule add /workspace/remotes/component-a.git component-a
git submodule add /workspace/remotes/component-b.git component-b
git submodule update --init --recursive

git add .
git commit -m "Add component submodules"

# Cleanup temp directories
rm -rf "$TEMP_A" "$TEMP_B"

echo "[SETUP] Repository initialization complete!"
echo "[SETUP] Repository structure:"
ls -la /workspace
echo "[SETUP] Submodule status:"
git submodule status

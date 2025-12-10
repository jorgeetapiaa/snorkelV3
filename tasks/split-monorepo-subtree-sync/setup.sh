#!/usr/bin/env bash
set -euo pipefail

echo "[SETUP] Creating monorepo with frontend and backend histories..."

cd /workspace

# Clean any existing state
rm -rf monorepo frontend-repo backend-repo remotes

# Configure git globally
git config --global user.name "Test User"
git config --global user.email "test@example.com"
git config --global init.defaultBranch main
git config --global --add safe.directory /workspace/monorepo
git config --global protocol.file.allow always

# Create monorepo with interleaved frontend/backend commits
mkdir -p monorepo
cd monorepo
git init

# Initial commit
echo "# Monorepo" > README.md
git add README.md
git commit -m "Initial monorepo commit"

# Frontend commits
mkdir -p frontend
echo "Frontend App v1.0" > frontend/app.js
echo "<!DOCTYPE html><html><body>Frontend</body></html>" > frontend/index.html
git add frontend/
git commit -m "Add initial frontend application"
git tag frontend-v1.0

echo "export const API_URL = '/api';" > frontend/config.js
git add frontend/
git commit -m "Add frontend configuration"

echo "Frontend App v1.1" > frontend/app.js
git add frontend/
git commit -m "Update frontend to v1.1"
git tag frontend-v1.1

# Backend commits
mkdir -p backend
echo "const express = require('express');" > backend/server.js
echo "DATABASE_URL=postgres://localhost/db" > backend/.env
git add backend/
git commit -m "Add initial backend server"
git tag backend-v1.0

echo "module.exports = { port: 3000 };" > backend/config.js
git add backend/
git commit -m "Add backend configuration"

echo "const express = require('express'); const app = express();" > backend/server.js
git add backend/
git commit -m "Update backend to v1.1"
git tag backend-v1.1

# More frontend commits
mkdir -p frontend/components
echo "export const Button = () => <button>Click</button>;" > frontend/components/Button.jsx
git add frontend/
git commit -m "Add frontend components"

# More backend commits
mkdir -p backend/routes
echo "module.exports = { get: () => 'Hello' };" > backend/routes/api.js
git add backend/
git commit -m "Add backend API routes"
git tag backend-v1.2

# Final interleaved commit
echo "Frontend App v2.0" > frontend/app.js
echo "const express = require('express'); const app = express(); app.listen(3000);" > backend/server.js
git add frontend/ backend/
git commit -m "Update both frontend and backend to v2.0"
git tag frontend-v2.0
git tag backend-v2.0

echo "[SETUP] Monorepo initialization complete!"
echo "[SETUP] Repository structure:"
ls -la /workspace/monorepo
echo ""
echo "[SETUP] Commit history:"
git log --oneline --all
echo ""
echo "[SETUP] Tags:"
git tag -l

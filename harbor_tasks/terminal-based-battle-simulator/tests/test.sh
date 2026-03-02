#!/bin/bash
set -e

if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
  exit 1
fi

cd /tests
npm install

export DEBIAN_FRONTEND=noninteractive
npx playwright install-deps chromium
npx playwright install chromium

if npm run test:e2e; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
  exit 1
fi

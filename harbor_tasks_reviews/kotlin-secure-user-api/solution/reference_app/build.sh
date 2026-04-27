#!/usr/bin/env bash
set -euo pipefail
cd /app
rm -rf build/classes
mkdir -p build/classes data logs
kotlinc -cp /opt/sqlite-jdbc.jar -d build/classes $(find src -name "*.kt")

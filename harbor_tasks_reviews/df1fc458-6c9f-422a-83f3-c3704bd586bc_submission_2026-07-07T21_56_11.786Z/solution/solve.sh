#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp "$SCRIPT_DIR/correct_src/radiocal.h" /app/environment/src/radiocal.h
cp "$SCRIPT_DIR/correct_src/config.c" /app/environment/src/config.c
cp "$SCRIPT_DIR/correct_src/api.c" /app/environment/src/api.c
cp "$SCRIPT_DIR/correct_src/analysis.c" /app/environment/src/analysis.c
cp "$SCRIPT_DIR/correct_src/db.c" /app/environment/src/db.c
cp "$SCRIPT_DIR/correct_src/state.c" /app/environment/src/state.c
cp "$SCRIPT_DIR/correct_src/util.c" /app/environment/src/util.c
cp "$SCRIPT_DIR/correct_src/main.c" /app/environment/src/main.c
TOOLCHAIN="/app/build/conan/build/Release/generators/conan_toolchain.cmake"
if [ -f "$TOOLCHAIN" ]; then
  cmake -S /app/environment -B /app/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN"
else
  cmake -S /app/environment -B /app/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_IGNORE_PATH="/usr/local/lib;/usr/local/include"
fi
cmake --build /app/build --target radiocal-run

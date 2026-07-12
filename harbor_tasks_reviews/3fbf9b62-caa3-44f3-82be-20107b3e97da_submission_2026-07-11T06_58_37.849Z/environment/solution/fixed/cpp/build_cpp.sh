#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD="$ROOT/build"
rm -rf "$BUILD"
mkdir -p "$BUILD" "$ROOT/../native"
if [ -z "${JAVA_HOME:-}" ]; then
  JAVA_HOME="$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")"
  export JAVA_HOME
fi
cmake -S "$ROOT" -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release
find "$ROOT/src" "$ROOT/jni" -name '*.cpp' -print0 | xargs -0 touch
cmake --build "$BUILD" --clean-first
cp "$BUILD/libxlsxfc_core.so" "$ROOT/../native/libxlsxfc_core.so"

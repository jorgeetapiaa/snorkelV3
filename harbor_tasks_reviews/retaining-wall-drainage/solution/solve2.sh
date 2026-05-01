#!/bin/bash
set -euo pipefail
mkdir -p /app/out
/app/bin/drainage-cli analyze

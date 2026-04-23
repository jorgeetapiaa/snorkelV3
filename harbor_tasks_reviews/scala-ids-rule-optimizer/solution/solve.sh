#!/usr/bin/env bash
# Master oracle — delegates to individual milestone scripts in order.
# Each script produces a complete standalone solution for its milestone;
# solve3.sh is the cumulative full-optimization oracle that passes all tests.
set -euo pipefail

DIR="$(dirname "$0")"
bash "$DIR/solve1.sh"   # M1: valid schema, per-rule threshold_param
bash "$DIR/solve2.sh"   # M2: hard constraints satisfied
bash "$DIR/solve3.sh"   # M3: full score optimisation (overwrites M2 output)

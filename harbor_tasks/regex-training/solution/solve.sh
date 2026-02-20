#!/bin/bash
# Run the solver that derives regex answers from level data via computation
# (mirrors tasks/regex-golf-challenge approach: load include/exclude, test
# candidate patterns, feed computed solutions to harness)
cd "$(dirname "$0")"
python3 solve.py

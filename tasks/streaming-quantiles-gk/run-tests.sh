#!/bin/bash

pip3 install pytest==8.1.1 --break-system-packages 2>/dev/null || pip3 install pytest==8.1.1

# Determine if we are in the container or local
if [ -d "/app" ]; then
    APP_DIR="/app"
else
    APP_DIR="."
fi

export PYTHONPATH=$APP_DIR:$PYTHONPATH
TEST_PATH="${TEST_DIR:-tests}"

# If running locally, tests might be in ./tests
if [ ! -d "$TEST_PATH" ]; then
    if [ -d "./tests" ]; then
        TEST_PATH="./tests"
    else
        echo "ERROR: Could not find tests directory"
        exit 1
    fi
fi

python3 -m pytest $TEST_PATH/test_outputs.py -rA
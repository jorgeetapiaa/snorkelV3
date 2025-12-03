#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

# Install curl
# Need to start mosquitto for the tests environment
if [ ! -f /tmp/mosquitto.conf ]; then
    echo "listener 1883" > /tmp/mosquitto.conf
    echo "allow_anonymous true" >> /tmp/mosquitto.conf
fi
mosquitto -c /tmp/mosquitto.conf -d
pip install pytest==8.0.0 pytest-asyncio==0.23.5 websockets==12.0 paho-mqtt==1.6.1 pyjwt==2.8.0 aiohttp==3.9.3 --break-system-packages
export PYTHONPATH=/app:$PYTHONPATH
TEST_PATH="${TEST_DIR:-/tests}"
echo "Listing TEST_PATH ($TEST_PATH):"
ls -R $TEST_PATH

pytest $TEST_PATH/test_outputs.py "$@" -rA
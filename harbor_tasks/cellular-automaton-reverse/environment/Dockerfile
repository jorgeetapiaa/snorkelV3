FROM python:3.13-slim-bookworm

# Install required system dependencies (binutils for PyInstaller)
RUN apt-get update && apt-get install -y --no-install-recommends \
    binutils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install PyInstaller for obfuscation (pinned version)
RUN pip install pyinstaller==6.11.1

# Copy simulator source temporarily
COPY ca_simulator.py /tmp/ca_simulator.py

# Compile simulator to binary to hide source code (Anti-Cheating)
RUN pyinstaller --onefile --name ca_sim /tmp/ca_simulator.py && \
    mv dist/ca_sim /usr/local/bin/ca_sim && \
    chmod +x /usr/local/bin/ca_sim && \
    rm -rf /tmp/ca_simulator.py build dist ca_sim.spec

# Create a wrapper script for easier invocation using printf for reliable newline handling
RUN printf '#!/bin/bash\n/usr/local/bin/ca_sim "$@"\n' > /usr/local/bin/casim && \
    chmod +x /usr/local/bin/casim

# Create test cases directory
RUN mkdir -p /app/test_cases

# Generate case_0 at BUILD TIME (agents need this to produce answer.txt)
COPY generate_case0.py /tmp/generate_case0.py
RUN python3 /tmp/generate_case0.py && rm /tmp/generate_case0.py

# Copy unseen test generator - will be run at TEST TIME (anti-cheating)
COPY generate_unseen_tests.py /app/generate_unseen_tests.py

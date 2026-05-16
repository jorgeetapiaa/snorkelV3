#!/bin/bash
set -e

# Copy and run the Python analysis script
cp /solution/analyze_ics_packets.py /app/analyze_ics_packets.py
cd /app
python3 analyze_ics_packets.py



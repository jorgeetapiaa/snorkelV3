#!/bin/bash

echo "[*] Starting AI-Assisted Exploitation Chain simulation..."

python3 /app/ai_agent_sim.py &
python3 /app/ivanti_epmm.py &
python3 /app/panos_sim.py &
python3 /app/fortios_sim.py &

wait

echo "[+] All attack simulations initialized"
echo "[+] Attack chain: AI Agent -> Ivanti EPMM -> PAN-OS -> FortiOS"
echo "[+] Artifacts generated in /tmp/"

# Keep container running for Harbor
exec sleep infinity

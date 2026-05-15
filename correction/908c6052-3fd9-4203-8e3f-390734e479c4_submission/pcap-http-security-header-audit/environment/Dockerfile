FROM python:3.13-slim

WORKDIR /app

# Install system dependencies: tshark (wireshark-common) for PCAP analysis
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    tshark \
    wireshark-common \
    && rm -rf /var/lib/apt/lists/*

# Copy PCAP file
COPY http_traffic.pcap /app/http_traffic.pcap


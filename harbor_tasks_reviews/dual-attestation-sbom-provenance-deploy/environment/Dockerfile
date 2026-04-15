FROM python:3.13-slim@sha256:8bc60ca09afaa8ea0d6d1220bde073bacfedd66a4bf8129cbdc8ef0e16c8a952

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends openssl && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /app/keys /app/build_output /app/deployed /logs/verifier
COPY keys/signing.key /app/keys/signing.key
COPY keys/signing.pub /app/keys/signing.pub
COPY build_output/ /app/build_output/
RUN chmod 600 /app/keys/signing.key
RUN openssl rsa -pubin -in /app/keys/signing.pub -outform DER 2>/dev/null | openssl dgst -sha256 -hex | awk '{print $2}' | tr -d '\n' > /app/keys/signing.pub.fingerprint
RUN echo "2025-06-15T12:00:00Z" > /app/current_time.txt
COPY gen_attestations.py /app/gen_attestations.py
RUN python3 /app/gen_attestations.py && \
    openssl dgst -sha256 -sign /app/keys/signing.key -out /app/sbom.json.sig /app/sbom.json && \
    openssl dgst -sha256 -sign /app/keys/signing.key -out /app/provenance.json.sig /app/provenance.json && \
    rm -f /app/gen_attestations.py

CMD ["/bin/bash"]

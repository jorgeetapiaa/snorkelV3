FROM ubuntu:24.04

WORKDIR /app

# Install exiftool for EXIF metadata extraction, plus Python and pytest for the
# verifier. All verifier dependencies are baked into the image so tests run
# fully offline (no curl/uv/pip at verifier runtime).
RUN apt-get update && apt-get install -y \
    libimage-exiftool-perl \
    python3 \
    python3-pip \
    && pip install --no-cache-dir --break-system-packages pytest==8.4.1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

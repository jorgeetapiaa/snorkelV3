FROM ubuntu:24.04

WORKDIR /app

# Install exiftool for EXIF metadata extraction
RUN apt-get update && apt-get install -y \
    libimage-exiftool-perl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app



FROM debian@sha256:f06537653ac770703bc45b4b113475bd402f451e85223f0f2837acbf89ab020a

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    g++ \
    cmake \
    libboost-all-dev \
    libssl-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Crow single-header (pre-downloaded, no network required)
COPY crow.h /usr/local/include/crow.h

# Install nlohmann/json single-header (pre-downloaded, no network required)
RUN mkdir -p /usr/local/include/nlohmann
COPY json.hpp /usr/local/include/nlohmann/json.hpp

WORKDIR /app

#!/bin/bash
set -e

SSL_PATH="/var/lib/ssl-data"

sed -i "s|^prefix=.*|prefix=${SSL_PATH}|" ${SSL_PATH}/lib/pkgconfig/*.pc
sed -i "s|^libdir=.*|libdir=\${prefix}/lib|" ${SSL_PATH}/lib/pkgconfig/*.pc

export OPENSSL_DIR="${SSL_PATH}"
export OPENSSL_LIB_DIR="${SSL_PATH}/lib"
export OPENSSL_INCLUDE_DIR="${SSL_PATH}/include"
export CFLAGS="-I${SSL_PATH}/include"
export LDFLAGS="-L${SSL_PATH}/lib -Wl,-rpath,${SSL_PATH}/lib"
export PKG_CONFIG_PATH="${SSL_PATH}/lib/pkgconfig"

apt-get update
apt-get install -y --no-install-recommends \
    gcc \
    libffi-dev \
    python3-dev \
    cargo \
    rustc \
    pkg-config

pip3 install --no-binary cryptography cryptography==42.0.5

python3 /app/verify_install.py

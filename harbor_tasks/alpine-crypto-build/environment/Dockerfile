FROM python:3.12-slim-bookworm

WORKDIR /app

RUN mkdir -p /app/build_logs /logs/verifier && chmod 777 /app /app/build_logs /logs

RUN apt-get update && apt-get install -y --no-install-recommends \
    libssl-dev \
    gcc \
    ca-certificates \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

ENV HIDDEN_SSL=/var/lib/ssl-data
RUN mkdir -p ${HIDDEN_SSL}/lib ${HIDDEN_SSL}/include/openssl ${HIDDEN_SSL}/lib/pkgconfig

RUN cp -r /usr/include/openssl/* ${HIDDEN_SSL}/include/openssl/ && \
    cp /usr/include/$(uname -m)-linux-gnu/openssl/* ${HIDDEN_SSL}/include/openssl/ && \
    cp /usr/lib/$(uname -m)-linux-gnu/libssl.so* ${HIDDEN_SSL}/lib/ && \
    cp /usr/lib/$(uname -m)-linux-gnu/libcrypto.so* ${HIDDEN_SSL}/lib/ && \
    cp /usr/lib/$(uname -m)-linux-gnu/pkgconfig/*.pc ${HIDDEN_SSL}/lib/pkgconfig/ && \
    sed -i "s|^prefix=.*|prefix=/usr/local/ssl-BROKEN|" ${HIDDEN_SSL}/lib/pkgconfig/*.pc && \
    sed -i "s|^libdir=.*|libdir=/usr/local/ssl-BROKEN/lib|" ${HIDDEN_SSL}/lib/pkgconfig/*.pc

RUN mkdir -p /opt/openssl/lib /opt/openssl/include && \
    ln -sf /nonexistent/libssl.so /opt/openssl/lib/libssl.so && \
    ln -sf /nonexistent/libcrypto.so /opt/openssl/lib/libcrypto.so && \
    touch /opt/openssl/include/.keep

RUN apt-get update && apt-get remove -y libssl-dev && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*

RUN echo "cryptography==42.0.5" > requirements.txt

RUN printf '%s\n' \
    'import sys' \
    'try:' \
    '    from cryptography.hazmat.primitives.asymmetric import rsa' \
    '    from cryptography.hazmat.backends import default_backend' \
    '    key = rsa.generate_private_key(public_exponent=65537, key_size=2048, backend=default_backend())' \
    '    print("Crypto module works")' \
    'except Exception as e:' \
    '    print(f"Verification failed: {e}", file=sys.stderr)' \
    '    sys.exit(1)' \
    > /app/verify_install.py

ENV OPENSSL_DIR=
ENV OPENSSL_LIB_DIR=
ENV OPENSSL_INCLUDE_DIR=
ENV PKG_CONFIG_PATH=

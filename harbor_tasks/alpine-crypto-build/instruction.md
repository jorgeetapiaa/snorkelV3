# Install Cryptography Package

A Python application requires the `cryptography` package (version 42.0.5).

## Requirements

1. Pre-built binary wheels are not permitted. You must compile from source.
2. The system does not have default OpenSSL development headers installed.

## Verification

The script `/app/verify_install.py` must execute successfully.

The build must produce a fully functional cryptography library. The following operations will be verified:
- RSA Signing and Verification
- AES Encryption/Decryption
- ChaCha20-Poly1305
- Elliptic Curve keys (EC)
- X25519 Key Exchange
- Scrypt KDF
- HKDF
- Diffie-Hellman Parameters
- Fernet Symmetric Encryption
- OpenSSL Backend integration
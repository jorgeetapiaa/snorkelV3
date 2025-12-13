import subprocess
import sys
import struct
import pytest


class TestCryptographyInstallation:

    def test_cryptography_installed(self):
        try:
            import cryptography
            assert cryptography.__version__ == "42.0.5", (
                f"Expected version 42.0.5, got {cryptography.__version__}"
            )
        except ImportError:
            pytest.fail("cryptography module not installed")

    def test_no_prebuilt_wheel_used(self):
        import importlib.metadata

        try:
            dist = importlib.metadata.distribution('cryptography')
        except importlib.metadata.PackageNotFoundError:
            pytest.fail("cryptography package not found")

        wheel_file = None
        for f in dist.files:
            if f.name == 'WHEEL':
                wheel_file = f
                break

        assert wheel_file is not None, "WHEEL metadata file not found"

        wheel_content = wheel_file.read_text()
        for line in wheel_content.split('\n'):
            if line.startswith('Tag:'):
                tag = line.split(':')[1].strip().lower()
                assert 'manylinux' not in tag, f"Prebuilt wheel detected: {tag}"
                assert 'musllinux' not in tag, f"Prebuilt wheel detected: {tag}"

        direct_url_file = None
        for f in dist.files:
            if f.name == 'direct_url.json':
                direct_url_file = f
                break
        
        if direct_url_file is not None:
            import json
            direct_url_content = json.loads(direct_url_file.read_text())
            url = direct_url_content.get('url', '')
            if url.startswith('http') and url.endswith('.whl'):
                pytest.fail(f"Prebuilt wheel installed from remote URL: {url}")

    def test_native_library_exists(self):
        import importlib.metadata
        import platform

        dist = importlib.metadata.distribution('cryptography')

        so_files = [f for f in dist.files if f.name.endswith('.so')]
        assert len(so_files) > 0, "No .so files found"

        so_path = str(so_files[0].locate())

        with open(so_path, 'rb') as f:
            magic = f.read(4)
            assert magic == b'\x7fELF', "Not a valid ELF binary"
            
            f.read(1)
            f.read(1)
            f.read(10)
            
            f.read(2)
            
            machine_bytes = f.read(2)
            machine = struct.unpack('<H', machine_bytes)[0]

            current_machine = platform.machine().lower()
            if 'aarch64' in current_machine or 'arm64' in current_machine:
                assert machine == 183, f"Library not for ARM64: machine={machine}"
            elif 'x86_64' in current_machine or 'amd64' in current_machine:
                assert machine == 62, f"Library not for x86_64: machine={machine}"

    def test_system_openssl_headers_removed(self):
        import os
        system_header_path = "/usr/include/openssl/opensslconf.h"
        assert not os.path.exists(system_header_path)


class TestCryptographicOperations:

    def test_rsa_sign_verify(self):
        from cryptography.hazmat.primitives.asymmetric import rsa, padding
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.backends import default_backend

        private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048, backend=default_backend()
        )
        message = b"test message"
        signature = private_key.sign(
            message, padding.PKCS1v15(), hashes.SHA256()
        )
        private_key.public_key().verify(
            signature, message, padding.PKCS1v15(), hashes.SHA256()
        )

    def test_aes_encryption(self):
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.backends import default_backend

        key = b'\x00' * 32
        iv = b'\x00' * 16
        plaintext = b'sixteen byte msg'
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()
        decryptor = cipher.decryptor()
        decrypted = decryptor.update(ciphertext) + decryptor.finalize()
        assert decrypted == plaintext

    def test_chacha20_poly1305(self):
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
        import os
        key = ChaCha20Poly1305.generate_key()
        chacha = ChaCha20Poly1305(key)
        nonce = os.urandom(12)
        data = b"secret data"
        ct = chacha.encrypt(nonce, data, None)
        assert chacha.decrypt(nonce, ct, None) == data

    def test_ec_keys(self):
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.backends import default_backend
        private_key = ec.generate_private_key(ec.SECP256R1(), default_backend())
        assert isinstance(private_key, ec.EllipticCurvePrivateKey)
        public_key = private_key.public_key()
        assert isinstance(public_key, ec.EllipticCurvePublicKey)

    def test_x25519_exchange(self):
        from cryptography.hazmat.primitives.asymmetric import x25519
        private_key = x25519.X25519PrivateKey.generate()
        peer_private_key = x25519.X25519PrivateKey.generate()
        shared_key = private_key.exchange(peer_private_key.public_key())
        peer_shared_key = peer_private_key.exchange(private_key.public_key())
        assert shared_key == peer_shared_key
        assert len(shared_key) == 32

    def test_scrypt(self):
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        from cryptography.hazmat.backends import default_backend
        salt = b"salt"
        kdf = Scrypt(
            salt=salt, length=32, n=2**14, r=8, p=1, backend=default_backend()
        )
        key = kdf.derive(b"my password")
        assert len(key) == 32
        
        kdf2 = Scrypt(
            salt=salt, length=32, n=2**14, r=8, p=1, backend=default_backend()
        )
        kdf2.verify(b"my password", key)

    def test_hkdf(self):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        from cryptography.hazmat.backends import default_backend
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b"handshake data",
            backend=default_backend()
        )
        key = hkdf.derive(b"input key material")
        assert len(key) == 32

    def test_dh_parameters(self):
        from cryptography.hazmat.primitives.asymmetric import dh
        from cryptography.hazmat.backends import default_backend
        parameters = dh.generate_parameters(generator=2, key_size=512, backend=default_backend())
        assert isinstance(parameters, dh.DHParameters)
        private_key = parameters.generate_private_key()
        assert isinstance(private_key, dh.DHPrivateKey)

    def test_fernet_symmetric(self):
        from cryptography.fernet import Fernet
        key = Fernet.generate_key()
        f = Fernet(key)
        token = f.encrypt(b"my deep dark secret")
        assert f.decrypt(token) == b"my deep dark secret"

    def test_hazmat_backend_openssl(self):
        from cryptography.hazmat.backends import default_backend
        backend = default_backend()
        assert hasattr(backend, 'openssl_version_text')
        version = backend.openssl_version_text()
        assert version is not None and 'OpenSSL' in version


class TestVerifyScript:

    def test_verify_script_runs(self):
        result = subprocess.run(
            [sys.executable, "/app/verify_install.py"],
            capture_output=True,
            text=True,
            timeout=60
        )
        assert result.returncode == 0, f"Script failed: {result.stderr}"
        assert "Crypto module works" in result.stdout

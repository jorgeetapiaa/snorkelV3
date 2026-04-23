"""Tests verifying Noise IK secure channel implementation."""

import hashlib
import hmac
import json
import os
import socket
import struct
import subprocess
import tempfile
import time
from pathlib import Path

# Fixed 32-byte seeds for deterministic test keys
INIT_STATIC_SEED = bytes.fromhex(
    "4a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f9"
)
RESP_STATIC_SEED = bytes.fromhex(
    "f9e8d7c6b5a493827160f5e4d3c2b1a009f8e7d6c5b4a392817060f5e4d3c2b1"
)
INIT_EPHEM_SEED = bytes.fromhex(
    "1111111111111111111111111111111111111111111111111111111111111111"
)
RESP_EPHEM_SEED = bytes.fromhex(
    "2222222222222222222222222222222222222222222222222222222222222222"
)

PROTOCOL_NAME = b"Noise_IK_25519_AESGCM_SHA256"


def _sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _hkdf_sha256(salt: bytes, ikm: bytes, num_outputs: int = 2) -> list[bytes]:
    """HKDF-SHA256 producing num_outputs 32-byte blocks (extract-then-expand)."""
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    blocks = []
    prev = b""
    for i in range(1, num_outputs + 1):
        prev = hmac.new(prk, prev + bytes([i]), hashlib.sha256).digest()
        blocks.append(prev)
    return blocks


def _nonce_bytes(counter: int) -> bytes:
    """4 zero bytes + 8-byte LE counter = 12-byte nonce."""
    return b"\x00\x00\x00\x00" + struct.pack("<Q", counter)


def _aes_gcm_encrypt(key: bytes, nonce: bytes, aad: bytes, plaintext: bytes) -> bytes:
    """AES-256-GCM encrypt, returns ciphertext || 16-byte tag."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    aead = AESGCM(key)
    return aead.encrypt(nonce, plaintext, aad)


def _aes_gcm_decrypt(key: bytes, nonce: bytes, aad: bytes, ciphertext: bytes) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    aead = AESGCM(key)
    return aead.decrypt(nonce, ciphertext, aad)


def _x25519_keypair(seed: bytes):
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

    priv = X25519PrivateKey.from_private_bytes(seed)
    return priv, priv.public_key()


def _x25519_dh(priv_key, pub_key) -> bytes:
    return priv_key.exchange(pub_key)


def _pub_bytes(pub_key) -> bytes:
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    return pub_key.public_bytes(Encoding.Raw, PublicFormat.Raw)


class RefSymmetricState:
    """Minimal reference Noise SymmetricState for verifying handshake math."""

    def __init__(self):
        name = PROTOCOL_NAME
        if len(name) <= 32:
            self.h = name + b"\x00" * (32 - len(name))
        else:
            self.h = _sha256(name)
        self.ck = self.h
        self.cipher_key = None
        self.nonce = 0

    def mix_hash(self, data: bytes):
        self.h = _sha256(self.h + data)

    def mix_key(self, dh_output: bytes):
        ck_new, k_new = _hkdf_sha256(self.ck, dh_output, 2)
        self.ck = ck_new
        self.cipher_key = k_new
        self.nonce = 0

    def encrypt_and_hash(self, plaintext: bytes) -> bytes:
        if self.cipher_key is None:
            ciphertext = plaintext
        else:
            nonce = _nonce_bytes(self.nonce)
            ciphertext = _aes_gcm_encrypt(self.cipher_key, nonce, self.h, plaintext)
            self.nonce += 1
        self.mix_hash(ciphertext)
        return ciphertext

    def decrypt_and_hash(self, ciphertext: bytes) -> bytes:
        if self.cipher_key is None:
            plaintext = ciphertext
        else:
            nonce = _nonce_bytes(self.nonce)
            plaintext = _aes_gcm_decrypt(self.cipher_key, nonce, self.h, ciphertext)
            self.nonce += 1
        self.mix_hash(ciphertext)
        return plaintext

    def split(self):
        k1, k2 = _hkdf_sha256(self.ck, b"", 2)
        return k1, k2


def reference_handshake():
    """Run a full IK handshake with fixed keys, return (channel_binding, msg1, msg2, msg3, split_keys)."""
    init_s_priv, init_s_pub = _x25519_keypair(INIT_STATIC_SEED)
    resp_s_priv, resp_s_pub = _x25519_keypair(RESP_STATIC_SEED)
    init_e_priv, init_e_pub = _x25519_keypair(INIT_EPHEM_SEED)
    resp_e_priv, resp_e_pub = _x25519_keypair(RESP_EPHEM_SEED)

    resp_s_pub_bytes = _pub_bytes(resp_s_pub)
    init_s_pub_bytes = _pub_bytes(init_s_pub)
    init_e_pub_bytes = _pub_bytes(init_e_pub)
    resp_e_pub_bytes = _pub_bytes(resp_e_pub)

    # Initiator builds msg1
    i_state = RefSymmetricState()
    i_state.mix_hash(resp_s_pub_bytes)  # pre-message

    i_state.mix_hash(init_e_pub_bytes)  # e
    i_state.mix_key(_x25519_dh(init_e_priv, resp_s_pub))  # DH(e, rs)
    enc_init_s = i_state.encrypt_and_hash(init_s_pub_bytes)  # EncryptAndHash(s)
    i_state.mix_key(_x25519_dh(init_s_priv, resp_s_pub))  # DH(s, rs)

    msg1 = init_e_pub_bytes + enc_init_s

    # Responder processes msg1 and builds msg2
    r_state = RefSymmetricState()
    r_state.mix_hash(resp_s_pub_bytes)  # pre-message

    r_state.mix_hash(init_e_pub_bytes)  # e
    r_state.mix_key(_x25519_dh(resp_s_priv, init_e_pub))  # DH(s, re)
    dec_init_s = r_state.decrypt_and_hash(enc_init_s)  # DecryptAndHash -> initiator s pub
    assert dec_init_s == init_s_pub_bytes
    r_state.mix_key(_x25519_dh(resp_s_priv, init_s_pub))  # DH(s, rs)

    r_state.mix_hash(resp_e_pub_bytes)  # e
    r_state.mix_key(_x25519_dh(resp_e_priv, init_e_pub))  # DH(e, re)
    r_state.mix_key(_x25519_dh(resp_s_priv, init_e_pub))  # DH(s, re)

    msg2 = resp_e_pub_bytes

    # Initiator processes msg2
    i_state.mix_hash(resp_e_pub_bytes)  # e
    i_state.mix_key(_x25519_dh(init_e_priv, resp_e_pub))  # DH(e, re)
    i_state.mix_key(_x25519_dh(init_e_priv, resp_s_pub))  # DH(e, rs)

    # msg3: initiator sends empty payload
    msg3_enc = i_state.encrypt_and_hash(b"")

    # Responder processes msg3
    r_state.decrypt_and_hash(msg3_enc)

    # Channel binding
    assert i_state.h == r_state.h
    channel_binding = i_state.h.hex()

    i_k1, i_k2 = i_state.split()
    r_k1, r_k2 = r_state.split()
    assert i_k1 == r_k1
    assert i_k2 == r_k2

    return channel_binding, msg1, msg2, msg3_enc, (i_k1, i_k2)


REKEY_INTERVAL = 65536


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("", 0))
        return s.getsockname()[1]



def _send_frame(sock, data: bytes):
    """Send a 4-byte big-endian length-prefixed frame."""
    sock.sendall(struct.pack(">I", len(data)) + data)


def _recv_frame(sock) -> bytes | None:
    """Receive a 4-byte big-endian length-prefixed frame."""
    header = b""
    while len(header) < 4:
        chunk = sock.recv(4 - len(header))
        if not chunk:
            return None
        header += chunk
    length = struct.unpack(">I", header)[0]
    data = b""
    while len(data) < length:
        chunk = sock.recv(length - len(data))
        if not chunk:
            return None
        data += chunk
    return data


def _ref_cipher_encrypt(key: bytes, nonce_counter: int, plaintext: bytes) -> tuple[bytes, int]:
    """Encrypt with reference CipherState, return (ciphertext, new_counter)."""
    nonce = _nonce_bytes(nonce_counter)
    ct = _aes_gcm_encrypt(key, nonce, b"", plaintext)
    return ct, nonce_counter + 1


def _ref_cipher_decrypt(key: bytes, nonce_counter: int, ciphertext: bytes) -> tuple[bytes, int]:
    """Decrypt with reference CipherState, return (plaintext, new_counter)."""
    nonce = _nonce_bytes(nonce_counter)
    pt = _aes_gcm_decrypt(key, nonce, b"", ciphertext)
    return pt, nonce_counter + 1


def _ref_rekey(key: bytes) -> bytes:
    """Rekey per Noise spec: ENCRYPT(k, maxnonce, zerolen, zeros) -> first 32 bytes."""
    max_nonce = _nonce_bytes(2**64 - 1)
    ct = _aes_gcm_encrypt(key, max_nonce, b"", b"\x00" * 32)
    return ct[:32]


def _ref_initiator_handshake(sock, init_s_seed, resp_s_pub_bytes_raw):
    """Perform the IK initiator handshake over a TCP socket using the reference
    implementation. Returns (channel_binding_hex, send_key, recv_key).

    This validates the live responder's protocol correctness: pre-message MixHash,
    DH ordering, EncryptAndHash with h as AD, msg3 empty payload, and HKDF split."""
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey

    init_s_priv = X25519PrivateKey.from_private_bytes(init_s_seed)
    init_s_pub = init_s_priv.public_key()
    init_s_pub_bytes = _pub_bytes(init_s_pub)
    resp_s_pub = X25519PublicKey.from_public_bytes(resp_s_pub_bytes_raw)

    # Generate random ephemeral
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey as EK
    init_e_priv = EK.generate()
    init_e_pub_bytes = _pub_bytes(init_e_priv.public_key())

    # Initialize SymmetricState
    ss = RefSymmetricState()
    ss.mix_hash(resp_s_pub_bytes_raw)  # IK pre-message

    # --- msg1: -> e, es, s, ss ---
    ss.mix_hash(init_e_pub_bytes)
    ss.mix_key(init_e_priv.exchange(resp_s_pub))                 # DH(e, rs)
    enc_s = ss.encrypt_and_hash(init_s_pub_bytes)                # EncryptAndHash(s)
    ss.mix_key(init_s_priv.exchange(resp_s_pub))                 # DH(s, rs)

    msg1 = init_e_pub_bytes + enc_s
    _send_frame(sock, msg1)

    # --- msg2: <- e, ee, se ---
    msg2 = _recv_frame(sock)
    assert msg2 is not None and len(msg2) >= 32, "msg2 too short or missing"
    re_pub_bytes = msg2[:32]
    re_pub = X25519PublicKey.from_public_bytes(re_pub_bytes)

    ss.mix_hash(re_pub_bytes)
    ss.mix_key(init_e_priv.exchange(re_pub))                     # DH(e, re)
    ss.mix_key(init_e_priv.exchange(resp_s_pub))                 # DH(e, rs)

    # --- msg3: -> empty payload (handshake confirmation) ---
    msg3 = ss.encrypt_and_hash(b"")
    _send_frame(sock, msg3)

    # Split
    channel_binding = ss.h.hex()
    k1, k2 = ss.split()
    return channel_binding, k1, k2


def _ref_responder_handshake(sock, resp_s_seed, init_s_pub_bytes_raw):
    """Reference IK responder side. Returns (binding_hex, k1, k2); k2 is resp->init."""
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey

    resp_s_priv = X25519PrivateKey.from_private_bytes(resp_s_seed)
    resp_s_pub = resp_s_priv.public_key()
    resp_s_pub_bytes = _pub_bytes(resp_s_pub)
    init_s_pub = X25519PublicKey.from_public_bytes(init_s_pub_bytes_raw)

    resp_e_priv = X25519PrivateKey.generate()
    resp_e_pub_bytes = _pub_bytes(resp_e_priv.public_key())

    ss = RefSymmetricState()
    ss.mix_hash(resp_s_pub_bytes)  # IK pre-message

    # msg1: -> e, es, s, ss
    msg1 = _recv_frame(sock)
    assert msg1 is not None and len(msg1) >= 32 + 48, (
        f"msg1 too short or missing: len={len(msg1) if msg1 else 0}"
    )
    init_e_pub_bytes = msg1[:32]
    enc_s = msg1[32:32 + 48]
    init_e_pub = X25519PublicKey.from_public_bytes(init_e_pub_bytes)

    ss.mix_hash(init_e_pub_bytes)
    ss.mix_key(resp_s_priv.exchange(init_e_pub))             # DH(s, re)
    dec_s = ss.decrypt_and_hash(enc_s)
    assert dec_s == init_s_pub_bytes_raw, (
        "decrypted initiator static key does not match expected"
    )
    ss.mix_key(resp_s_priv.exchange(init_s_pub))             # DH(s, rs)

    # msg2: <- e, ee, se
    ss.mix_hash(resp_e_pub_bytes)
    ss.mix_key(resp_e_priv.exchange(init_e_pub))             # DH(e, re)
    ss.mix_key(resp_s_priv.exchange(init_e_pub))             # DH(s, re)
    _send_frame(sock, resp_e_pub_bytes)

    # msg3: -> empty payload (handshake confirmation)
    msg3 = _recv_frame(sock)
    assert msg3 is not None, "msg3 missing"
    dec3 = ss.decrypt_and_hash(msg3)
    assert dec3 == b"", f"msg3 plaintext must be empty, got {dec3!r}"

    channel_binding = ss.h.hex()
    k1, k2 = ss.split()
    return channel_binding, k1, k2


def _write_key_file(tmpdir: str, name: str, priv_seed: bytes) -> str:
    """Write a JSON key file, return its path."""
    priv, pub = _x25519_keypair(priv_seed)
    from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat

    priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_bytes = _pub_bytes(pub)
    path = os.path.join(tmpdir, name)
    with open(path, "w") as f:
        json.dump({"private": priv_bytes.hex(), "public": pub_bytes.hex()}, f)
    return path


# File existence tests

def test_noise_py_exists():
    """Core protocol module noise.py must exist."""
    assert Path("/app/noise.py").exists()


def test_initiator_py_exists():
    """Initiator CLI entry point must exist."""
    assert Path("/app/initiator.py").exists()


def test_responder_py_exists():
    """Responder CLI entry point must exist."""
    assert Path("/app/responder.py").exists()


def test_keygen_py_exists():
    """Key generation script must exist."""
    assert Path("/app/keygen.py").exists()


# Keygen format test

def test_keygen_output_format():
    """keygen.py must output JSON with private and public keys as 64-char hex strings."""
    result = subprocess.run(
        ["python", "/app/keygen.py"], capture_output=True, text=True, timeout=10
    )
    assert result.returncode == 0, f"keygen failed: {result.stderr}"
    data = json.loads(result.stdout)
    assert "private" in data and "public" in data
    assert len(data["private"]) == 64 and all(c in "0123456789abcdef" for c in data["private"].lower())
    assert len(data["public"]) == 64 and all(c in "0123456789abcdef" for c in data["public"].lower())


# Canary string test

def test_protocol_name_in_noise():
    """noise.py must contain the exact protocol name string."""
    content = Path("/app/noise.py").read_text()
    assert "Noise_IK_25519_AESGCM_SHA256" in content


# Reference handshake correctness

def test_reference_handshake_computes():
    """Reference handshake math must produce matching channel binding on both sides."""
    channel_binding, msg1, msg2, msg3, (k1, k2) = reference_handshake()
    assert len(channel_binding) == 64
    assert len(k1) == 32 and len(k2) == 32
    assert k1 != k2


# Integration tests

def test_handshake_channel_binding_match():
    """Both sides must produce identical CHANNEL_BINDING tokens after handshake."""
    with tempfile.TemporaryDirectory() as tmpdir:
        init_key = _write_key_file(tmpdir, "init.json", INIT_STATIC_SEED)
        resp_key = _write_key_file(tmpdir, "resp.json", RESP_STATIC_SEED)
        port = _free_port()

        resp_proc = subprocess.Popen(
            ["python", "/app/responder.py", "--key", resp_key, "--host", "127.0.0.1", "--port", str(port)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        time.sleep(0.5)

        init_proc = subprocess.Popen(
            [
                "python", "/app/initiator.py",
                "--key", init_key,
                "--remote-key", resp_key,
                "--host", "127.0.0.1",
                "--port", str(port),
            ],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

        # Wait for handshake to complete
        time.sleep(2)

        # Close stdin to trigger clean shutdown
        init_proc.stdin.close()
        resp_proc.stdin.close()

        init_proc.wait(timeout=5)
        resp_proc.wait(timeout=5)

        init_stderr = init_proc.stderr.read().decode()
        resp_stderr = resp_proc.stderr.read().decode()

        init_binding = None
        resp_binding = None
        for line in init_stderr.splitlines():
            if line.startswith("CHANNEL_BINDING:"):
                init_binding = line.split(":", 1)[1].strip()
        for line in resp_stderr.splitlines():
            if line.startswith("CHANNEL_BINDING:"):
                resp_binding = line.split(":", 1)[1].strip()

        assert init_binding is not None, f"Initiator did not print CHANNEL_BINDING. stderr: {init_stderr}"
        assert resp_binding is not None, f"Responder did not print CHANNEL_BINDING. stderr: {resp_stderr}"
        assert init_binding == resp_binding, (
            f"Channel bindings differ: init={init_binding}, resp={resp_binding}"
        )


# Failure tests

def test_wrong_remote_key_fails():
    """Initiator pointing to wrong responder public key must fail during handshake."""
    with tempfile.TemporaryDirectory() as tmpdir:
        init_key = _write_key_file(tmpdir, "init.json", INIT_STATIC_SEED)
        resp_key = _write_key_file(tmpdir, "resp.json", RESP_STATIC_SEED)
        # Create a fake remote key file with a different key
        wrong_seed = b"\xff" * 32
        wrong_key = _write_key_file(tmpdir, "wrong.json", wrong_seed)
        port = _free_port()

        resp_proc = subprocess.Popen(
            ["python", "/app/responder.py", "--key", resp_key, "--host", "127.0.0.1", "--port", str(port)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        time.sleep(0.5)

        init_proc = subprocess.Popen(
            [
                "python", "/app/initiator.py",
                "--key", init_key,
                "--remote-key", wrong_key,
                "--host", "127.0.0.1",
                "--port", str(port),
            ],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

        # At least one side should fail
        try:
            init_proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            init_proc.kill()
            init_proc.wait()
        try:
            resp_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            resp_proc.kill()
            resp_proc.wait()

        # Either non-zero exit or no matching channel bindings
        init_stderr = init_proc.stderr.read().decode()
        resp_stderr = resp_proc.stderr.read().decode()
        init_binding = None
        resp_binding = None
        for line in init_stderr.splitlines():
            if line.startswith("CHANNEL_BINDING:"):
                init_binding = line.split(":", 1)[1].strip()
        for line in resp_stderr.splitlines():
            if line.startswith("CHANNEL_BINDING:"):
                resp_binding = line.split(":", 1)[1].strip()

        failed = (
            init_proc.returncode != 0
            or resp_proc.returncode != 0
            or init_binding is None
            or resp_binding is None
            or init_binding != resp_binding
        )
        assert failed, "Handshake with wrong remote key should not succeed"


# Cross-implementation handshake: reference initiator talks to live responder
# This is the strongest possible test — if the reference can handshake and exchange
# messages with the live code, the implementation MUST correctly implement:
# pre-message MixHash, DH ordering, EncryptAndHash with h as AD, msg3 empty payload,
# nonce format, HKDF split direction, and length-prefixed framing.

def test_reference_initiator_vs_live_responder():
    """A reference Noise IK initiator performs a handshake with the live responder over TCP.
    Validates pre-message MixHash, msg3 empty payload, associated data usage during
    EncryptAndHash, DH ordering, and HKDF split — any deviation causes decryption failure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        resp_key = _write_key_file(tmpdir, "resp.json", RESP_STATIC_SEED)
        _, resp_s_pub = _x25519_keypair(RESP_STATIC_SEED)
        resp_s_pub_bytes = _pub_bytes(resp_s_pub)
        port = _free_port()

        # Start live responder
        resp_proc = subprocess.Popen(
            ["python", "/app/responder.py", "--key", resp_key,
             "--host", "127.0.0.1", "--port", str(port)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        time.sleep(0.5)

        try:
            # Connect as reference initiator
            sock = socket.create_connection(("127.0.0.1", port), timeout=5)
            sock.settimeout(5)

            binding, send_key, recv_key = _ref_initiator_handshake(
                sock, INIT_STATIC_SEED, resp_s_pub_bytes
            )

            # Verify the live responder printed a matching channel binding
            # Give it a moment to flush stderr
            time.sleep(0.5)

            # Send a transport message using our reference CipherState
            test_msg = b"cross-impl-check"
            ct, _ = _ref_cipher_encrypt(send_key, 0, test_msg)
            _send_frame(sock, ct)
            time.sleep(0.5)

            # Close to trigger responder shutdown
            sock.close()
            resp_proc.stdin.close()
            resp_proc.wait(timeout=5)

            resp_stderr = resp_proc.stderr.read().decode()
            resp_stdout = resp_proc.stdout.read().decode()

            # Check channel binding match
            resp_binding = None
            for line in resp_stderr.splitlines():
                if line.startswith("CHANNEL_BINDING:"):
                    resp_binding = line.split(":", 1)[1].strip()

            assert resp_binding is not None, (
                f"Responder did not print CHANNEL_BINDING. stderr: {resp_stderr}"
            )
            assert resp_binding == binding, (
                f"Channel binding mismatch: ref={binding}, live={resp_binding}. "
                "This means the live implementation differs from the Noise IK spec "
                "(wrong pre-message MixHash, DH ordering, AD usage, or msg3 content)."
            )

            # Check that the responder decrypted our message
            assert "cross-impl-check" in resp_stdout, (
                f"Responder failed to decrypt reference-encrypted message. stdout: {resp_stdout}. "
                "This means the transport CipherState (split keys, nonce format, or AD) "
                "differs from the spec."
            )
        finally:
            if resp_proc.poll() is None:
                resp_proc.kill()
                resp_proc.wait()


# Rekey cross-implementation: patch the rekey interval to a small value and verify
# the live responder rekeys at the correct boundary using the reference initiator.

def test_rekey_cross_implementation():
    """Patches the literal 65536 across all /app/*.py files to 10, then the reference
    initiator sends 11 messages — rekeying after message 10. If the live responder
    doesn't rekey at the same boundary with the correct algorithm, message 11 will
    fail to decrypt.

    This validates: rekey trigger at the configured interval, rekey algorithm (encrypt
    32 zero bytes with nonce 2^64-1, take first 32 bytes), and nonce counter reset."""
    import re
    import glob

    test_interval = 10
    app_files = glob.glob("/app/*.py")
    originals = {}

    try:
        # Replace the literal 65536 (the rekey interval from the spec) with a small
        # value across all /app/*.py files so we can test rekey over TCP without
        # sending 65537 messages. The constant may live in noise.py, responder.py,
        # or any module — this patches wherever it appears.
        any_patched = False
        for fpath in app_files:
            p = Path(fpath)
            code = p.read_text()
            patched_code = re.sub(
                r'\b(?:65536|0x10000)\b|2\s*\*\*\s*16|1\s*<<\s*16',
                str(test_interval), code,
            )
            if patched_code != code:
                originals[fpath] = code
                p.write_text(patched_code)
                any_patched = True
        if not any_patched:
            import pytest
            pytest.skip(
                "No /app/*.py file contains the literal 65536 — "
                "cannot verify rekey by patching"
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            resp_key = _write_key_file(tmpdir, "resp.json", RESP_STATIC_SEED)
            _, resp_s_pub = _x25519_keypair(RESP_STATIC_SEED)
            resp_s_pub_bytes = _pub_bytes(resp_s_pub)
            port = _free_port()

            # Start patched responder
            resp_proc = subprocess.Popen(
                ["python", "/app/responder.py", "--key", resp_key,
                 "--host", "127.0.0.1", "--port", str(port)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            time.sleep(0.5)

            try:
                sock = socket.create_connection(("127.0.0.1", port), timeout=5)
                sock.settimeout(5)

                # Reference initiator handshake
                binding, send_key, recv_key = _ref_initiator_handshake(
                    sock, INIT_STATIC_SEED, resp_s_pub_bytes
                )

                # Send test_interval messages (pre-rekey)
                nonce = 0
                for i in range(test_interval):
                    msg = f"msg-{i}".encode()
                    ct, nonce = _ref_cipher_encrypt(send_key, nonce, msg)
                    _send_frame(sock, ct)

                # Now rekey on reference side (same as what responder should do)
                send_key = _ref_rekey(send_key)
                nonce = 0

                # Send post-rekey message
                ct, nonce = _ref_cipher_encrypt(send_key, nonce, b"POST_REKEY_OK")
                _send_frame(sock, ct)

                time.sleep(1)
                sock.close()
                resp_proc.stdin.close()
                resp_proc.wait(timeout=5)

                resp_stdout = resp_proc.stdout.read().decode()

                assert "POST_REKEY_OK" in resp_stdout, (
                    f"Post-rekey message not decrypted by responder. stdout: {resp_stdout}. "
                    "The responder failed to rekey at the correct boundary or uses a "
                    "different rekey algorithm than the spec (encrypt 32 zero bytes with "
                    "nonce 2^64-1, first 32 bytes of ciphertext become new key)."
                )
            finally:
                if resp_proc.poll() is None:
                    resp_proc.kill()
                    resp_proc.wait()
    finally:
        # Always restore original code
        for fpath, code in originals.items():
            Path(fpath).write_text(code)


# Mirror coverage: live initiator receive path.
# Symmetric to test_reference_initiator_vs_live_responder — a reference Noise IK
# responder handshakes with the live initiator, then sends a transport frame so we
# can verify the initiator's recv loop decrypts with empty AD and prints plaintext.

def test_live_initiator_vs_reference_responder():
    """Live initiator vs reference responder: handshake matches, and the initiator
    decrypts a transport frame and prints it to stdout."""
    with tempfile.TemporaryDirectory() as tmpdir:
        init_key = _write_key_file(tmpdir, "init.json", INIT_STATIC_SEED)
        resp_key = _write_key_file(tmpdir, "resp.json", RESP_STATIC_SEED)
        _, init_s_pub = _x25519_keypair(INIT_STATIC_SEED)
        init_s_pub_bytes = _pub_bytes(init_s_pub)

        # Bind listener before spawning initiator so connect() won't race
        listen_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listen_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listen_sock.bind(("127.0.0.1", 0))
        port = listen_sock.getsockname()[1]
        listen_sock.listen(1)
        listen_sock.settimeout(5)

        init_proc = subprocess.Popen(
            ["python", "/app/initiator.py",
             "--key", init_key,
             "--remote-key", resp_key,
             "--host", "127.0.0.1",
             "--port", str(port)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

        try:
            conn, _addr = listen_sock.accept()
            conn.settimeout(5)

            binding, k1, k2 = _ref_responder_handshake(
                conn, RESP_STATIC_SEED, init_s_pub_bytes
            )

            # resp->init transport key is k2
            test_msg = b"cross-impl-check"
            ct, _ = _ref_cipher_encrypt(k2, 0, test_msg)
            _send_frame(conn, ct)
            time.sleep(0.5)

            conn.close()
            listen_sock.close()
            init_proc.stdin.close()
            init_proc.wait(timeout=5)

            init_stderr = init_proc.stderr.read().decode()
            init_stdout = init_proc.stdout.read().decode()

            init_binding = None
            for line in init_stderr.splitlines():
                if line.startswith("CHANNEL_BINDING:"):
                    init_binding = line.split(":", 1)[1].strip()

            assert init_binding is not None, (
                f"Initiator did not print CHANNEL_BINDING. stderr: {init_stderr}"
            )
            assert init_binding == binding, (
                f"Channel binding mismatch: ref={binding}, live={init_binding}. "
                "Live initiator differs from the Noise IK spec (wrong pre-message "
                "MixHash, DH ordering, AD usage, or msg3 content)."
            )
            assert "cross-impl-check" in init_stdout, (
                f"Initiator failed to decrypt reference-encrypted frame. "
                f"stdout: {init_stdout}. This means the initiator's recv-side "
                "CipherState (k2 split half, nonce format, or AD on transport "
                "frames) differs from the spec, or the recv loop does not print "
                "plaintext to stdout."
            )
        finally:
            if init_proc.poll() is None:
                init_proc.kill()
                init_proc.wait()
            try:
                listen_sock.close()
            except OSError:
                pass


# Mirror rekey coverage: live initiator recv-side rekey at the configured interval.

def test_rekey_cross_implementation_initiator():
    """Patch 65536 -> 10, then check the initiator rekeys its recv side at the
    boundary: reference responder sends 10 frames, rekeys, and the 11th must still
    decrypt on the live initiator."""
    import re
    import glob

    test_interval = 10
    app_files = glob.glob("/app/*.py")
    originals = {}

    try:
        any_patched = False
        for fpath in app_files:
            p = Path(fpath)
            code = p.read_text()
            patched_code = re.sub(
                r'\b(?:65536|0x10000)\b|2\s*\*\*\s*16|1\s*<<\s*16',
                str(test_interval), code,
            )
            if patched_code != code:
                originals[fpath] = code
                p.write_text(patched_code)
                any_patched = True
        if not any_patched:
            import pytest
            pytest.skip(
                "No /app/*.py file contains the literal 65536 — "
                "cannot verify rekey by patching"
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            init_key = _write_key_file(tmpdir, "init.json", INIT_STATIC_SEED)
            resp_key = _write_key_file(tmpdir, "resp.json", RESP_STATIC_SEED)
            _, init_s_pub = _x25519_keypair(INIT_STATIC_SEED)
            init_s_pub_bytes = _pub_bytes(init_s_pub)

            listen_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            listen_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listen_sock.bind(("127.0.0.1", 0))
            port = listen_sock.getsockname()[1]
            listen_sock.listen(1)
            listen_sock.settimeout(5)

            init_proc = subprocess.Popen(
                ["python", "/app/initiator.py",
                 "--key", init_key,
                 "--remote-key", resp_key,
                 "--host", "127.0.0.1",
                 "--port", str(port)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )

            try:
                conn, _addr = listen_sock.accept()
                conn.settimeout(5)

                binding, k1, k2 = _ref_responder_handshake(
                    conn, RESP_STATIC_SEED, init_s_pub_bytes
                )

                # Send test_interval frames on resp->init (k2), pre-rekey
                nonce = 0
                for i in range(test_interval):
                    msg = f"msg-{i}".encode()
                    ct, nonce = _ref_cipher_encrypt(k2, nonce, msg)
                    _send_frame(conn, ct)

                # Rekey resp->init side (what live initiator's recv state should do)
                k2 = _ref_rekey(k2)
                nonce = 0

                ct, nonce = _ref_cipher_encrypt(k2, nonce, b"POST_REKEY_OK")
                _send_frame(conn, ct)

                time.sleep(1)
                conn.close()
                listen_sock.close()
                init_proc.stdin.close()
                init_proc.wait(timeout=5)

                init_stdout = init_proc.stdout.read().decode()

                assert "POST_REKEY_OK" in init_stdout, (
                    f"Post-rekey message not decrypted by initiator. "
                    f"stdout: {init_stdout}. The initiator failed to rekey its "
                    "recv state at the correct boundary or uses a different "
                    "rekey algorithm than the spec (encrypt 32 zero bytes with "
                    "nonce 2^64-1, first 32 bytes of ciphertext become new key)."
                )
            finally:
                if init_proc.poll() is None:
                    init_proc.kill()
                    init_proc.wait()
                try:
                    listen_sock.close()
                except OSError:
                    pass
    finally:
        # Always restore original code
        for fpath, code in originals.items():
            Path(fpath).write_text(code)

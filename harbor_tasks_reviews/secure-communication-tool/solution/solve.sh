#!/bin/bash
set -euo pipefail

# Write noise.py - core protocol classes
cat <<'PY' >/app/noise.py
import hashlib
import hmac
import struct

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PROTOCOL_NAME = b"Noise_IK_25519_AESGCM_SHA256"

def _sha256(data):
    return hashlib.sha256(data).digest()

def _hkdf_sha256(salt, ikm, num_outputs=2):
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    blocks = []
    prev = b""
    for i in range(1, num_outputs + 1):
        prev = hmac.new(prk, prev + bytes([i]), hashlib.sha256).digest()
        blocks.append(prev)
    return blocks

def _nonce_bytes(counter):
    return b"\x00\x00\x00\x00" + struct.pack("<Q", counter)


class CipherState:
    def __init__(self, key=None):
        self.key = key
        self.nonce = 0

    def has_key(self):
        return self.key is not None

    def encrypt_with_ad(self, ad, plaintext):
        if self.key is None:
            return plaintext
        aead = AESGCM(self.key)
        nonce = _nonce_bytes(self.nonce)
        ct = aead.encrypt(nonce, plaintext, ad)
        self.nonce += 1
        return ct

    def decrypt_with_ad(self, ad, ciphertext):
        if self.key is None:
            return ciphertext
        aead = AESGCM(self.key)
        nonce = _nonce_bytes(self.nonce)
        pt = aead.decrypt(nonce, ciphertext, ad)
        self.nonce += 1
        return pt

    def rekey(self):
        max_nonce = _nonce_bytes(2**64 - 1)
        aead = AESGCM(self.key)
        ct = aead.encrypt(max_nonce, b"\x00" * 32, b"")
        self.key = ct[:32]
        self.nonce = 0


class SymmetricState:
    def __init__(self):
        name = PROTOCOL_NAME
        if len(name) <= 32:
            self.h = name + b"\x00" * (32 - len(name))
        else:
            self.h = _sha256(name)
        self.ck = self.h
        self._cipher = CipherState()

    def mix_hash(self, data):
        self.h = _sha256(self.h + data)

    def mix_key(self, dh_output):
        ck_new, k_new = _hkdf_sha256(self.ck, dh_output, 2)
        self.ck = ck_new
        self._cipher = CipherState(k_new)

    def encrypt_and_hash(self, plaintext):
        if self._cipher.has_key():
            ciphertext = self._cipher.encrypt_with_ad(self.h, plaintext)
        else:
            ciphertext = plaintext
        self.mix_hash(ciphertext)
        return ciphertext

    def decrypt_and_hash(self, ciphertext):
        if self._cipher.has_key():
            plaintext = self._cipher.decrypt_with_ad(self.h, ciphertext)
        else:
            plaintext = ciphertext
        self.mix_hash(ciphertext)
        return plaintext

    def split(self):
        k1, k2 = _hkdf_sha256(self.ck, b"", 2)
        return CipherState(k1), CipherState(k2)


class HandshakeState:
    def __init__(self, s_priv, s_pub, rs_pub=None, is_initiator=True):
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

        self.s_priv = s_priv
        self.s_pub_bytes = s_pub.public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.rs_pub = rs_pub
        self.rs_pub_bytes = rs_pub.public_bytes(Encoding.Raw, PublicFormat.Raw) if rs_pub else None
        self.is_initiator = is_initiator
        self.ss = SymmetricState()
        self.e_priv = None
        self.e_pub_bytes = None
        self.re_pub_bytes = None

    def _gen_ephemeral(self):
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        self.e_priv = X25519PrivateKey.generate()
        pub = self.e_priv.public_key()
        self.e_pub_bytes = pub.public_bytes(Encoding.Raw, PublicFormat.Raw)

    def _dh(self, priv, pub_bytes):
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
        pub = X25519PublicKey.from_public_bytes(pub_bytes)
        return priv.exchange(pub)

    def initialize(self):
        if self.is_initiator:
            self.ss.mix_hash(self.rs_pub_bytes)
        else:
            self.ss.mix_hash(self.s_pub_bytes)

    def write_message1(self):
        self._gen_ephemeral()
        self.ss.mix_hash(self.e_pub_bytes)
        self.ss.mix_key(self._dh(self.e_priv, self.rs_pub_bytes))
        enc_s = self.ss.encrypt_and_hash(self.s_pub_bytes)
        self.ss.mix_key(self._dh(self.s_priv, self.rs_pub_bytes))
        return self.e_pub_bytes + enc_s

    def read_message1(self, msg):
        ie_pub_bytes = msg[:32]
        enc_is = msg[32:]
        self.re_pub_bytes = ie_pub_bytes
        self.ss.mix_hash(ie_pub_bytes)
        self.ss.mix_key(self._dh(self.s_priv, ie_pub_bytes))
        is_pub_bytes = self.ss.decrypt_and_hash(enc_is)
        self.rs_pub_bytes = is_pub_bytes
        self.ss.mix_key(self._dh(self.s_priv, is_pub_bytes))

    def write_message2(self):
        self._gen_ephemeral()
        self.ss.mix_hash(self.e_pub_bytes)
        self.ss.mix_key(self._dh(self.e_priv, self.re_pub_bytes))
        self.ss.mix_key(self._dh(self.s_priv, self.re_pub_bytes))
        return self.e_pub_bytes

    def read_message2(self, msg):
        re_pub_bytes = msg[:32]
        self.re_pub_bytes = re_pub_bytes
        self.ss.mix_hash(re_pub_bytes)
        self.ss.mix_key(self._dh(self.e_priv, re_pub_bytes))
        self.ss.mix_key(self._dh(self.e_priv, self.rs_pub_bytes))

    def write_message3(self):
        return self.ss.encrypt_and_hash(b"")

    def read_message3(self, msg):
        self.ss.decrypt_and_hash(msg)

    def get_channel_binding(self):
        return self.ss.h.hex()

    def split(self):
        return self.ss.split()
PY

# Write keygen.py
cat <<'PY' >/app/keygen.py
import json
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption

priv = X25519PrivateKey.generate()
pub = priv.public_key()
priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
pub_bytes = pub.public_bytes(Encoding.Raw, PublicFormat.Raw)
print(json.dumps({"private": priv_bytes.hex(), "public": pub_bytes.hex()}))
PY

# Write responder.py
cat <<'PY' >/app/responder.py
import argparse
import json
import socket
import struct
import sys
import threading

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption

sys.path.insert(0, "/app")
from noise import HandshakeState

REKEY_INTERVAL = 65536

def load_key(path):
    with open(path) as f:
        data = json.load(f)
    priv = X25519PrivateKey.from_private_bytes(bytes.fromhex(data["private"]))
    pub = priv.public_key()
    return priv, pub

def send_frame(sock, data):
    frame = struct.pack(">I", len(data)) + data
    sock.sendall(frame)

def recv_frame(sock):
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

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", required=True, type=int)
    args = parser.parse_args()

    s_priv, s_pub = load_key(args.key)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((args.host, args.port))
    server.listen(1)
    conn, addr = server.accept()
    server.close()

    try:
        hs = HandshakeState(s_priv, s_pub, rs_pub=None, is_initiator=False)
        hs.initialize()

        msg1 = recv_frame(conn)
        hs.read_message1(msg1)

        msg2 = hs.write_message2()
        send_frame(conn, msg2)

        msg3 = recv_frame(conn)
        hs.read_message3(msg3)

        channel_binding = hs.get_channel_binding()
        print(f"CHANNEL_BINDING:{channel_binding}", file=sys.stderr, flush=True)

        cs_recv, cs_send = hs.split()
        recv_count = 0
        send_count = 0

        def receiver():
            nonlocal recv_count
            try:
                while True:
                    frame = recv_frame(conn)
                    if frame is None:
                        break
                    pt = cs_recv.decrypt_with_ad(b"", frame)
                    recv_count += 1
                    if recv_count >= REKEY_INTERVAL:
                        cs_recv.rekey()
                        recv_count = 0
                    print(pt.decode(), flush=True)
            except Exception:
                pass

        t = threading.Thread(target=receiver, daemon=True)
        t.start()

        for line in sys.stdin:
            line = line.rstrip("\n")
            ct = cs_send.encrypt_with_ad(b"", line.encode())
            send_count += 1
            if send_count >= REKEY_INTERVAL:
                cs_send.rekey()
                send_count = 0
            send_frame(conn, ct)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
PY

# Write initiator.py
cat <<'PY' >/app/initiator.py
import argparse
import json
import socket
import struct
import sys
import threading

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption

sys.path.insert(0, "/app")
from noise import HandshakeState

REKEY_INTERVAL = 65536

def load_key(path):
    with open(path) as f:
        data = json.load(f)
    priv = X25519PrivateKey.from_private_bytes(bytes.fromhex(data["private"]))
    pub = priv.public_key()
    return priv, pub

def load_public_key(path):
    with open(path) as f:
        data = json.load(f)
    pub = X25519PublicKey.from_public_bytes(bytes.fromhex(data["public"]))
    return pub

def send_frame(sock, data):
    frame = struct.pack(">I", len(data)) + data
    sock.sendall(frame)

def recv_frame(sock):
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

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", required=True)
    parser.add_argument("--remote-key", required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", required=True, type=int)
    args = parser.parse_args()

    s_priv, s_pub = load_key(args.key)
    rs_pub = load_public_key(args.remote_key)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((args.host, args.port))

    try:
        hs = HandshakeState(s_priv, s_pub, rs_pub=rs_pub, is_initiator=True)
        hs.initialize()

        msg1 = hs.write_message1()
        send_frame(sock, msg1)

        msg2 = recv_frame(sock)
        hs.read_message2(msg2)

        msg3 = hs.write_message3()
        send_frame(sock, msg3)

        channel_binding = hs.get_channel_binding()
        print(f"CHANNEL_BINDING:{channel_binding}", file=sys.stderr, flush=True)

        cs_send, cs_recv = hs.split()
        send_count = 0
        recv_count = 0

        def receiver():
            nonlocal recv_count
            try:
                while True:
                    frame = recv_frame(sock)
                    if frame is None:
                        break
                    pt = cs_recv.decrypt_with_ad(b"", frame)
                    recv_count += 1
                    if recv_count >= REKEY_INTERVAL:
                        cs_recv.rekey()
                        recv_count = 0
                    print(pt.decode(), flush=True)
            except Exception:
                pass

        t = threading.Thread(target=receiver, daemon=True)
        t.start()

        for line in sys.stdin:
            line = line.rstrip("\n")
            ct = cs_send.encrypt_with_ad(b"", line.encode())
            send_count += 1
            if send_count >= REKEY_INTERVAL:
                cs_send.rekey()
                send_count = 0
            send_frame(sock, ct)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        sock.close()

if __name__ == "__main__":
    main()
PY

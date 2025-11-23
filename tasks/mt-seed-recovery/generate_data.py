#!/usr/bin/env python3
"""Generate test data for the mt-seed-recovery task."""

import os
import random
import json
from pathlib import Path
from hashlib import sha256

BASE_SEED = 1678887000
DAYS_WINDOW = 30
NUM_VALID_FILES = 9
NUM_RED_HERRINGS = 3
NUM_FILES = NUM_VALID_FILES + NUM_RED_HERRINGS

RED_HERRING_CONFIG = {
    'different_seed_1': 86400,
    'different_seed_2': -86400,
    'corrupted': None,
}

plaintexts = []

zip_header = bytes([0x50, 0x4B, 0x03, 0x04])
zip_data = zip_header + b'\x14\x00\x00\x00\x08\x00' + b'file.txt' + b'\x00' * 20
zip_data += b'This is a test file inside the ZIP archive.\n' * 20
zip_data += bytes([0x50, 0x4B, 0x05, 0x06]) + b'\x00' * 18
plaintexts.append(("archive.zip", zip_data))

binary_data = bytes([0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07]) * 15
binary_data += b'\xFF' * 30 + b'\x00' * 40
plaintexts.append(("binary.dat", binary_data))

pdf_header = bytes([0x25, 0x50, 0x44, 0x46, 0x2D])
pdf_data = pdf_header + b'1.4\n'
pdf_data += b'%PDF document content for testing seed recovery.\n' * 30
pdf_data += b'xref\n0 0\ntrailer\n<< /Size 0 /Root 1 0 R >>\nstartxref\n0\n%%EOF\n'
plaintexts.append(("document.pdf", pdf_data))

png_header = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
png_data = png_header + b'\x00' * 8 + b'IHDR' + b'\x00' * 20 + b'IEND\xAE\x42\x60\x82'
png_data += b'\n' * 100
plaintexts.append(("image1.png", png_data))

png_header2 = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
png_data2 = png_header2 + b'\x00' * 8 + b'IHDR' + b'\x00' * 20 + b'IEND\xAE\x42\x60\x82'
png_data2 += b'\x00' * 150
plaintexts.append(("image2.png", png_data2))

text1 = b"ERROR: Connection timeout. Server: 2001:0db8:85a3:0000:0000:8a2e:0370:7334\n"
text1 += b"FileNotFoundError: /path/to/config.json - This error occurs when the specified file cannot be located.\n"
text1 += b"Invalid JSON syntax at line 42: expected ',' or '}'.\n"
text1 += b"Additional log entries for larger file size testing.\n" * 10
plaintexts.append(("log1.txt", text1))

text2 = b"HTTP 404 Not Found: The requested resource /api/v1/users/12345 does not exist.\n"
text2 += b"Database connection failed: unable to connect to postgresql://localhost:5432/mydb\n"
text2 += b"TypeError: 'NoneType' object is not iterable at function process_data()\n"
text2 += b"More detailed error messages for comprehensive testing.\n" * 15
plaintexts.append(("log2.txt", text2))

jpeg_header = bytes([0xFF, 0xD8, 0xFF])
jpeg_data = jpeg_header + b'\xE0\x00\x10JFIF\x00\x01' + b'\x00' * 80
jpeg_data += b'\xFF\xD9' + b'\x00' * 100
plaintexts.append(("photo.jpg", jpeg_data))

text3 = b"System Report: Memory usage at 85%. CPU load: 2.3 average.\n"
text3 += b"Network latency: 12ms average. Disk I/O: 450 MB/s.\n"
text3 += b"Active connections: 1247. Failed requests: 3.\n"
text3 += b"Additional system metrics for comprehensive testing.\n" * 8
plaintexts.append(("report.txt", text3))

fake_data1 = b'\x00' * 50 + b'\xFF' * 50 + b'\xAA' * 50
plaintexts.append(("fake_data.bin", fake_data1))

suspicious_text = b"This file looks valid but is encrypted with a different seed.\n"
suspicious_text += b"It should be identified as a red herring during recovery.\n" * 5
plaintexts.append(("suspicious.txt", suspicious_text))

trash_data = b'\x00' * 150
plaintexts.append(("trash.dat", trash_data))

data_dir = Path("data")
encrypted_dir = data_dir / "encrypted"
encrypted_dir.mkdir(parents=True, exist_ok=True)

encrypted_files = []
mtimes = []
file_metadata = []
valid_files = []
invalid_files = []

mtime_offsets = [-15 * 86400, -10 * 86400, -5 * 86400, 0, 5 * 86400, 10 * 86400, 12 * 86400, 15 * 86400, -8 * 86400, 8 * 86400, -12 * 86400, 12 * 86400]

base_seed_rng = random.Random(BASE_SEED)

red_herring_indices = {
    9: 'different_seed_1',
    10: 'different_seed_2',
    11: 'corrupted',
}

for i, (filename, plaintext) in enumerate(plaintexts):
    is_valid = True
    file_seed = BASE_SEED
    seed_offset = 0
    herring_type = None

    if i in red_herring_indices:
        is_valid = False
        herring_type = red_herring_indices[i]

        if herring_type == 'corrupted':
            corrupted_rng = random.Random(BASE_SEED + 999999)
            encrypted = bytes(corrupted_rng.getrandbits(8) for _ in range(150))
            plaintext_hash = None
            file_seed = None
            seed_offset = None
        else:
            seed_offset = RED_HERRING_CONFIG[herring_type]
            file_seed = BASE_SEED + seed_offset
            file_rng = random.Random(file_seed)
            keystream = bytes(file_rng.getrandbits(8) for _ in range(len(plaintext)))
            encrypted = bytes(a ^ b for a, b in zip(plaintext, keystream))
            plaintext_hash = sha256(plaintext).hexdigest()
    else:
        keystream = bytes(base_seed_rng.getrandbits(8) for _ in range(len(plaintext)))
        encrypted = bytes(a ^ b for a, b in zip(plaintext, keystream))
        plaintext_hash = sha256(plaintext).hexdigest()

    file_mtime = int(BASE_SEED + mtime_offsets[i % len(mtime_offsets)])
    mtimes.append(file_mtime)

    encrypted_path = encrypted_dir / f"{filename}.enc"
    encrypted_path.write_bytes(encrypted)

    encrypted_files.append((encrypted_path, file_mtime))

    file_metadata.append({
        "filename": f"{filename}.enc",
        "plaintext_hash": plaintext_hash,
        "mtime": file_mtime,
        "seed": file_seed,
        "seed_offset": seed_offset,
        "is_valid": is_valid
    })

    if is_valid:
        valid_files.append(f"{filename}.enc")
    else:
        invalid_files.append(f"{filename}.enc")

for file_path, mtime in encrypted_files:
    os.utime(file_path, (mtime, mtime))

metadata = {
    "level": 4,
    "base_seed": BASE_SEED,
    "days_window": DAYS_WINDOW,
    "valid_files": valid_files,
    "invalid_files": invalid_files,
    "files": file_metadata
}

metadata_path = data_dir / "metadata.json"
with open(metadata_path, 'w') as f:
    json.dump(metadata, f, indent=2)

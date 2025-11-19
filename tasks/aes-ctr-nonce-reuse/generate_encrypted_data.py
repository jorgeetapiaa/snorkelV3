#!/usr/bin/env python3
"""
Generate binary format messages encrypted with AES-CTR using nonce reuse.
This creates a many-time-pad vulnerability exploitable via multi-time-pad techniques.
"""
from pathlib import Path
from Crypto.Cipher import AES
import gzip
import bz2
import lzma
import os

# AES-CTR configuration
# Fixed key/nonce for reproducibility (non-trivial values to prevent guessing)
KEY = bytes.fromhex("a3f5c8e2d1b9a7c4e6f8d2b5a9c3e7f1")  # 128-bit AES key
NONCE = bytes.fromhex("9b2d4f6a8c1e3b5d")  # 64-bit nonce (reused across all messages)
COUNTER = 0  # Counter starts at 0

# Red herring key/nonce (for wrong messages)
RED_HERRING_KEY = bytes.fromhex("fedcba9876543210fedcba9876543210")
RED_HERRING_NONCE = bytes.fromhex("ffffffffffffffff")

# Task configuration
KEYSTREAM_LENGTH = 1024
NUM_MESSAGES = 12
TARGET_INDEX = 10  # Target at index 10 (after 2 long + 8 short messages)

# Create encrypted directory
encrypted_dir = Path(os.environ.get("AES_ENCRYPTED_DIR", "/app/encrypted"))
encrypted_dir.mkdir(parents=True, exist_ok=True)

# Binary format headers and data
elf_header = bytes([0x7F, 0x45, 0x4C, 0x46, 0x02, 0x01, 0x01, 0x00])  # ELF64
pe_header = bytes([0x4D, 0x5A, 0x90, 0x00, 0x03, 0x00, 0x00, 0x00])  # PE32+
macho_header = bytes([0xFE, 0xED, 0xFA, 0xCE, 0x00, 0x00, 0x00, 0x01])  # Mach-O
coff_header = bytes([0x00, 0x00])  # COFF (starts with optional header)
sqlite_header = b"SQLite format 3\x00"
java_header = bytes([0xCA, 0xFE, 0xBA, 0xBE, 0x00, 0x00, 0x00, 0x37])  # Java class
tiff_header = bytes([0x49, 0x49, 0x2A, 0x00])  # TIFF little-endian
wasm_header = bytes([0x00, 0x61, 0x73, 0x6D, 0x01, 0x00, 0x00, 0x00])  # WASM
protobuf_header = bytes([0x08, 0x96, 0x01, 0x12, 0x07])  # Protobuf
gzip_header = bytes([0x1F, 0x8B, 0x08, 0x00])  # GZIP
png_header = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])  # PNG
zip_header = bytes([0x50, 0x4B, 0x03, 0x04])  # ZIP
dwarf_header = bytes([0x00, 0x00, 0x00, 0x00, 0x04, 0x00, 0x00, 0x00])  # DWARF
btf_header = bytes([0x9F, 0xEB, 0x01, 0x00])  # BTF

# Long binary messages (>150 bytes) - only 2 for keystream coverage
# These provide the primary keystream recovery points
long_binary_plaintexts = [
    # ELF64 executable with extended header and section data
    elf_header + bytes([0x02, 0x00, 0x3E, 0x00, 0x01, 0x00, 0x00, 0x00]) + \
    b"\x00" * 16 + bytes([0x40, 0x00, 0x38, 0x00, 0x01, 0x00, 0x00, 0x00]) + \
    b"\x00" * 24 + bytes([0x01, 0x00, 0x00, 0x00, 0x05, 0x00, 0x00, 0x00]) + \
    b"\x00" * 32 + bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]) + \
    b"\x00" * 40 + bytes([0x00, 0x10, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]) + \
    b"\x00" * 48,

    # PE32+ executable with extended headers
    pe_header + bytes([0x04, 0x00, 0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00]) + \
    bytes([0xB8, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]) + \
    bytes([0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]) + \
    b"\x00" * 16 + bytes([0x0E, 0x1F, 0xBA, 0x0E, 0x00, 0xB4, 0x09, 0xCD]) + \
    bytes([0x21, 0xB8, 0x01, 0x4C, 0xCD, 0x21, 0x54, 0x68]) + \
    b"\x00" * 24 + bytes([0x50, 0x45, 0x00, 0x00, 0x64, 0x86, 0x00, 0x00]) + \
    b"\x00" * 32 + bytes([0x0B, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]) + \
    b"\x00" * 40,
]

# Short binary messages (<100 bytes) - 28 messages for minimal data challenge
# Most messages are short, making statistical analysis nearly impossible
short_binary_plaintexts = [
    # ELF variants
    elf_header + bytes([0x02, 0x00, 0x3E, 0x00, 0x01, 0x00, 0x00, 0x00]) + b"\x00" * 16 + bytes([0x40, 0x00, 0x38, 0x00]) + b"\x00" * 20,
    elf_header + bytes([0x01, 0x00, 0x3E, 0x00, 0x01, 0x00, 0x00, 0x00]) + b"\x00" * 16 + bytes([0x34, 0x00, 0x20, 0x00]) + b"\x00" * 20,
    
    # PE variants
    pe_header + bytes([0x04, 0x00, 0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00]) + bytes([0xB8, 0x00, 0x00, 0x00]) + b"\x00" * 16 + bytes([0x0E, 0x1F, 0xBA, 0x0E]) + b"\x00" * 20,
    pe_header + bytes([0x05, 0x00, 0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00]) + bytes([0xB8, 0x00, 0x00, 0x00]) + b"\x00" * 16 + bytes([0x0E, 0x1F, 0xBA, 0x0E]) + b"\x00" * 20,
    
    # Mach-O
    macho_header + bytes([0x00, 0x00, 0x00, 0x01, 0x07, 0x00, 0x00, 0x00]) + b"\x00" * 16 + bytes([0x01, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    
    # COFF
    coff_header + bytes([0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]) + b"\x00" * 16 + bytes([0x14, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    
    # SQLite
    sqlite_header + b"\x00" * 16 + bytes([0x10, 0x00, 0x01, 0x01]) + b"\x00" * 20,
    sqlite_header + b"\x00" * 16 + bytes([0x10, 0x00, 0x01, 0x02]) + b"\x00" * 20,
    
    # Java class
    java_header + bytes([0x00, 0x03, 0x00, 0x0D, 0x07, 0x00, 0x0E]) + b"\x00" * 20,
    java_header + bytes([0x00, 0x03, 0x00, 0x0D, 0x07, 0x00, 0x0F]) + b"\x00" * 20,
    
    # TIFF
    tiff_header + bytes([0x08, 0x00, 0x00, 0x00, 0x0D, 0x01, 0x00, 0x00]) + b"\x00" * 20,
    tiff_header + bytes([0x08, 0x00, 0x00, 0x00, 0x0E, 0x01, 0x00, 0x00]) + b"\x00" * 20,
    
    # WASM
    wasm_header + bytes([0x01, 0x00, 0x00, 0x00, 0x01, 0x60, 0x00, 0x00]) + b"\x00" * 20,
    wasm_header + bytes([0x01, 0x00, 0x00, 0x00, 0x01, 0x60, 0x01, 0x00]) + b"\x00" * 20,
    
    # Protobuf
    protobuf_header + bytes([0x1A, 0x07, 0x08, 0x01, 0x12, 0x03]) + b"\x00" * 20,
    protobuf_header + bytes([0x1A, 0x07, 0x08, 0x02, 0x12, 0x03]) + b"\x00" * 20,
    
    # GZIP
    gzip_header + bytes([0x00, 0x00, 0x00, 0x00, 0x02, 0xFF, 0x00, 0x00]) + b"\x00" * 20,
    gzip_header + bytes([0x00, 0x00, 0x00, 0x00, 0x03, 0xFF, 0x00, 0x00]) + b"\x00" * 20,
    
    # PNG
    png_header + bytes([0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52]) + b"\x00" * 20,
    png_header + bytes([0x00, 0x00, 0x00, 0x0E, 0x49, 0x48, 0x44, 0x52]) + b"\x00" * 20,
    
    # ZIP
    zip_header + bytes([0x14, 0x00, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    zip_header + bytes([0x15, 0x00, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    
    # DWARF
    dwarf_header + bytes([0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    
    # BTF
    btf_header + bytes([0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    
    # Additional binary patterns
    bytes([0x4D, 0x5A, 0x90, 0x00, 0x03, 0x00, 0x00, 0x00, 0x04, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    bytes([0x7F, 0x45, 0x4C, 0x46, 0x02, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00]) + b"\x00" * 20,
    bytes([0xCA, 0xFE, 0xBA, 0xBE, 0x00, 0x00, 0x00, 0x37, 0x00, 0x03, 0x00, 0x0D]) + b"\x00" * 20,
    bytes([0x1F, 0x8B, 0x08, 0x00, 0x00, 0x00, 0x00, 0x00, 0x02, 0xFF, 0x00, 0x00]) + b"\x00" * 20,
    
    # Additional short binary messages
    bytes([0x50, 0x4B, 0x05, 0x06]) + b"\x00" * 16 + bytes([0x00, 0x00, 0x00, 0x00]) + b"\x00" * 20,  # ZIP end-of-central-directory
    bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0x00, 0x00, 0x00, 0x0D]) + b"\x00" * 20,  # PNG variant
    bytes([0x1F, 0x8B, 0x08, 0x08]) + bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0xFF]) + b"\x00" * 20,  # GZIP variant
    bytes([0x42, 0x5A, 0x68]) + bytes([0x39, 0x31, 0x41, 0x59, 0x26, 0x53, 0x59]) + b"\x00" * 20,  # BZIP2 header
    bytes([0xFD, 0x37, 0x7A, 0x58, 0x5A, 0x00]) + b"\x00" * 20,  # XZ/LZMA header
    bytes([0x00, 0x00, 0x00, 0x18, 0x66, 0x74, 0x79, 0x70]) + b"\x00" * 20,  # MP4/QuickTime
    bytes([0x52, 0x49, 0x46, 0x46]) + bytes([0x00, 0x00, 0x00, 0x00, 0x57, 0x45, 0x42, 0x50]) + b"\x00" * 20,  # WebP
    bytes([0x4F, 0x67, 0x67, 0x53]) + b"\x00" * 20,  # OGG
    bytes([0x25, 0x50, 0x44, 0x46]) + b"\x00" * 20,  # PDF
    bytes([0x47, 0x49, 0x46, 0x38, 0x39, 0x61]) + b"\x00" * 20,  # GIF89a
]

# Target message (binary format, medium length, ~120 bytes, positioned at index 18)
# Use a distinctive binary pattern that can be identified
target_plaintext = (
    bytes([0x53, 0x45, 0x43, 0x52, 0x45, 0x54, 0x5F, 0x4D, 0x53, 0x47]) +  # "SECRET_MSG" in hex
    bytes([0x46, 0x4C, 0x41, 0x47, 0x2D, 0x43, 0x54, 0x52, 0x2D, 0x4E, 0x4F, 0x4E, 0x43, 0x45, 0x2D, 0x52, 0x45, 0x55, 0x53, 0x45, 0x2D, 0x4D, 0x41, 0x58]) +  # "FLAG-CTR-NONCE-REUSE-MAX"
    b"\x00" * 20 +
    bytes([0x54, 0x41, 0x52, 0x47, 0x45, 0x54, 0x5F, 0x52, 0x45, 0x51, 0x55, 0x49, 0x52, 0x45, 0x53, 0x5F, 0x4B, 0x45, 0x59, 0x53, 0x54, 0x52, 0x45, 0x41, 0x4D]) +  # "TARGET_REQUIRES_KEYSTREAM"
    b"\x00" * 40
)

# Message arrangement: 2 long + 8 short + target + 1 more = 12 total
plaintexts = (
    long_binary_plaintexts +  # 2 messages (indices 0-1)
    short_binary_plaintexts[:8] +  # 8 messages (indices 2-9)
    [target_plaintext] +  # Target at index 10
    [short_binary_plaintexts[8]]  # 1 more message (index 11) to reach 12 total
)

# Ensure we have exactly NUM_MESSAGES
plaintexts = list(plaintexts[:NUM_MESSAGES])

# Chain references removed for simplification

def generate_keystream(length: int, key: bytes = None, nonce: bytes = None) -> bytes:
    """Generate AES-CTR keystream of specified length."""
    if key is None:
        key = KEY
    if nonce is None:
        nonce = NONCE
    cipher = AES.new(key, AES.MODE_CTR, nonce=nonce, initial_value=COUNTER)
    # Generate keystream by encrypting zeros
    keystream = cipher.encrypt(b'\x00' * length)
    return keystream

def compress_data(plaintext: bytes, compression_type: str, compression_level: int) -> bytes:
    """Compress plaintext with specified type and level."""
    if compression_type == "gzip":
        return gzip.compress(plaintext, compresslevel=compression_level, mtime=0)
    elif compression_type == "bz2":
        return bz2.compress(plaintext, compresslevel=compression_level)
    elif compression_type == "lzma":
        return lzma.compress(plaintext, preset=compression_level)
    elif compression_type == "none":
        return plaintext
    else:
        raise ValueError(f"Unknown compression type: {compression_type}")

# Generate the main keystream
keystream = generate_keystream(KEYSTREAM_LENGTH)

# All messages use the same key/nonce
red_herring_indices = []

# Assign compression types and levels deterministically
# All messages use gzip with compression level 6
compression_types = []
compression_levels = []
for i in range(NUM_MESSAGES):
    compression_types.append("gzip")
    compression_levels.append(6)

# Select polyglot messages (combine two binary formats)
polyglot_indices = sorted([1, 3, 5, 9, 11, 13, 19, 21])
polyglot_types = {
    1: "elf_zip", 3: "pdf_zip", 5: "java_zip",
    9: "elf_zip", 11: "pdf_zip", 13: "java_zip",
    19: "elf_zip", 21: "pdf_zip",
}

# Create polyglot messages by combining format headers
pdf_header = bytes([0x25, 0x50, 0x44, 0x46])
for poly_idx in polyglot_indices:
    if poly_idx < len(plaintexts):
        poly_type = polyglot_types.get(poly_idx, "elf_zip")
        original = plaintexts[poly_idx]
        
        if poly_type == "elf_zip":
            plaintexts[poly_idx] = elf_header[:8] + zip_header + original[8:]
        elif poly_type == "pdf_zip":
            plaintexts[poly_idx] = pdf_header + zip_header + original[4:]
        elif poly_type == "java_zip":
            plaintexts[poly_idx] = java_header[:4] + zip_header + original[4:]

# Encrypt all messages
# First, determine the maximum compressed length to ensure keystreams are long enough
max_compressed_len = 0
for i, plaintext in enumerate(plaintexts):
    compressed = compress_data(plaintext, compression_types[i], compression_levels[i])
    max_compressed_len = max(max_compressed_len, len(compressed))

# Extend keystream if needed (AES-CTR is deterministic, so first KEYSTREAM_LENGTH bytes remain the same)
if len(keystream) < max_compressed_len:
    extended_keystream = generate_keystream(max_compressed_len)
    keystream = extended_keystream

for i, plaintext in enumerate(plaintexts):
    # All messages use the same keystream (red herrings removed)
    msg_keystream = keystream
    compressed = compress_data(plaintext, compression_types[i], compression_levels[i])
    # Full XOR encryption (standard AES-CTR)
    ciphertext = bytes(compressed[j] ^ msg_keystream[j] for j in range(len(compressed)))
    
    output_path = encrypted_dir / f"msg_{i:02d}.bin"
    output_path.write_bytes(ciphertext)
    
    status = []
    if i in red_herring_indices:
        status.append("RED_HERRING")
    if i in polyglot_indices:
        status.append(f"POLYGLOT:{polyglot_types.get(i, 'none')}")
    status_str = " [" + ", ".join(status) + "]" if status else ""
    print(f"Generated {output_path} ({len(ciphertext)} bytes, {compression_types[i]}:{compression_levels[i]}{status_str})")

# Encrypt target identifier
target_identifier = b"msg_10.bin"
target_identifier_encrypted = bytes(target_identifier[i] ^ keystream[i] for i in range(len(target_identifier)))
(encrypted_dir / "target.bin").write_bytes(target_identifier_encrypted)

# Save keystream for validation (save only the first KEYSTREAM_LENGTH bytes)
keystream_path = Path(os.environ.get("AES_KEYSTREAM_PATH", "/tmp/keystream.bin"))
keystream_path.parent.mkdir(parents=True, exist_ok=True)
keystream_path.write_bytes(keystream[:KEYSTREAM_LENGTH])

# Summary
short_count = sum(1 for p in plaintexts if len(p) < 100)
compression_counts = {ct: compression_types.count(ct) for ct in ["gzip", "bz2", "lzma", "none"]}

print(f"\nGenerated {NUM_MESSAGES} messages with {KEYSTREAM_LENGTH}-byte keystream")
print(f"Target: msg_{TARGET_INDEX:02d}.bin | Short messages: {short_count}/{NUM_MESSAGES}")
print(f"Compression: {compression_counts} | Red herrings: {len(red_herring_indices)} | Polyglots: {len(polyglot_indices)}")
print("Chain: 0 → 7 → 15 → 23 → 18 (self-referential chain to target)")
print(f"Keystream saved to {keystream_path}")

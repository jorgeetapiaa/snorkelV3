#!/usr/bin/env python3
"""Generate test archive with CRC-32C (Castagnoli) checksums.

Archive format:
  ARCHIVE HEADER (16 bytes):
    Magic: "ARCV" (4 bytes ASCII)
    Version: u16 LE (= 1)
    Entry count: u16 LE
    Reserved: 8 bytes (zeroed)

  ENTRY (variable):
    Name length: u16 LE
    Name: [u8; name_length] (UTF-8)
    Data length: u32 LE
    Data: [u8; data_length]
    Padding: zeroed to next 512-byte boundary from start of Data
      i.e., pad_len = (512 - (data_length % 512)) % 512
    CRC-32C: u32 BE (Castagnoli, over Data only, not padding)
"""

import struct
import sys


def crc32c(data: bytes) -> int:
    """Compute CRC-32C (Castagnoli) with polynomial 0x1EDC6F41."""
    POLY = 0x82F63B78  # bit-reversed Castagnoli
    crc = 0xFFFFFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ POLY
            else:
                crc >>= 1
    return crc ^ 0xFFFFFFFF


def make_entry(name: str, data: bytes, corrupt: bool = False) -> bytes:
    """Build one archive entry."""
    name_bytes = name.encode("utf-8")
    name_len = len(name_bytes)
    data_len = len(data)
    pad_len = (512 - (data_len % 512)) % 512

    checksum = crc32c(data)
    if corrupt:
        # flip a few bits in the data but keep the original checksum
        corrupted = bytearray(data)
        if len(corrupted) > 4:
            corrupted[2] ^= 0xAA
            corrupted[4] ^= 0x55
        elif len(corrupted) > 0:
            corrupted[0] ^= 0xFF
        data = bytes(corrupted)

    buf = bytearray()
    buf += struct.pack("<H", name_len)
    buf += name_bytes
    buf += struct.pack("<I", data_len)
    buf += data
    buf += b"\x00" * pad_len
    buf += struct.pack(">I", checksum)  # big-endian CRC
    return bytes(buf)


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "test.archive"

    entries = []

    # Entry 1: small text, not aligned (triggers padding logic)
    entries.append(make_entry(
        "config.json",
        b'{"version":"2.4.1","mode":"production","workers":8}',
        corrupt=False,
    ))

    # Entry 2: exactly 512 bytes (no padding needed)
    entries.append(make_entry(
        "block_aligned.dat",
        bytes(range(256)) * 2,
        corrupt=False,
    ))

    # Entry 3: larger data, not aligned
    sensor_data = b"SENSOR_READING:" + bytes([
        (i * 7 + 13) & 0xFF for i in range(700)
    ])
    entries.append(make_entry(
        "readings/sensor_001.bin",
        sensor_data,
        corrupt=False,
    ))

    # Entry 4: corrupted (data modified after CRC was computed)
    entries.append(make_entry(
        "logs/access_2024.log",
        b"2024-01-15T08:30:00Z GET /api/v2/status 200 OK\n" * 20,
        corrupt=True,
    ))

    # Entry 5: another corrupted entry, small
    entries.append(make_entry(
        "metadata.xml",
        b"<meta><created>2024-03-01</created><author>system</author></meta>",
        corrupt=True,
    ))

    # Entry 6: valid, single byte (edge case)
    entries.append(make_entry(
        "marker.flag",
        b"\x01",
        corrupt=False,
    ))

    # Build archive
    entry_count = len(entries)
    header = b"ARCV"
    header += struct.pack("<H", 1)            # version
    header += struct.pack("<H", entry_count)  # entry count
    header += b"\x00" * 8                     # reserved

    archive = header
    for e in entries:
        archive += e

    with open(out_path, "wb") as f:
        f.write(archive)

    print(f"Generated {out_path}: {len(archive)} bytes, {entry_count} entries")

    # Print verification info
    print("\nEntry checksums (CRC-32C, Castagnoli):")
    verify_entries = [
        ("config.json", b'{"version":"2.4.1","mode":"production","workers":8}'),
        ("block_aligned.dat", bytes(range(256)) * 2),
        ("readings/sensor_001.bin", b"SENSOR_READING:" + bytes([(i*7+13) & 0xFF for i in range(700)])),
        ("logs/access_2024.log", b"2024-01-15T08:30:00Z GET /api/v2/status 200 OK\n" * 20),
        ("metadata.xml", b"<meta><created>2024-03-01</created><author>system</author></meta>"),
        ("marker.flag", b"\x01"),
    ]
    for name, data in verify_entries:
        c = crc32c(data)
        print(f"  {name:30s}  CRC-32C = 0x{c:08X}  len={len(data)}")


if __name__ == "__main__":
    main()

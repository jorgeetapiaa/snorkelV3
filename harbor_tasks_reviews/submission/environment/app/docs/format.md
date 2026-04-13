# ARCV Archive Format Specification

Version 1.0

## Overview

The ARCV format stores multiple named data entries in a single archive
file. Each entry carries an integrity checksum to detect data corruption
during storage or transfer.

## Archive Header

The archive begins with a fixed 16-byte header:

| Offset | Size    | Type     | Description              |
|--------|---------|----------|--------------------------|
| 0      | 4 bytes | ASCII    | Magic bytes: `ARCV`      |
| 4      | 2 bytes | u16 LE   | Format version (= 1)     |
| 6      | 2 bytes | u16 LE   | Number of entries         |
| 8      | 8 bytes | reserved | Must be zero             |

## Entry Layout

Entries follow the header sequentially with no gaps between them.

| Field          | Size                | Type    | Description                                  |
|----------------|---------------------|---------|----------------------------------------------|
| name_length    | 2 bytes             | u16 LE  | Length of entry name in bytes                 |
| name           | name_length bytes   | UTF-8   | Entry name (may contain path separators)      |
| data_length    | 4 bytes             | u32 LE  | Length of entry data in bytes                 |
| data           | data_length bytes   | raw     | Entry payload                                |
| padding        | variable            | zeroes  | Pad data to next 512-byte boundary (see note) |
| checksum       | 4 bytes             | u32 BE  | CRC-32 integrity checksum, stored big-endian |

### Padding

After the data field, zero bytes are appended so that the total data
region (data + padding) is a multiple of 512 bytes. The padding length
is calculated as:

    pad_length = (512 - (data_length mod 512)) mod 512

If data_length is already a multiple of 512, no padding is added
(pad_length = 0).

### Checksum

Each entry's integrity checksum is computed over the data field only.
Padding bytes are excluded from the checksum computation.

Parameters:

- Polynomial: 0x1EDC6F41, bit-reversed form: 0x82F63B78
- Initial value: 0xFFFFFFFF
- Final XOR: 0xFFFFFFFF
- Input reflection: yes
- Output reflection: yes

The resulting 32-bit checksum is stored in big-endian byte order
immediately after the padding.

## Byte Order

All multi-byte integer fields use little-endian byte order, except
for the checksum field which uses big-endian.

## Constraints

- Maximum entry name length: 65535 bytes
- Maximum data length per entry: 4294967295 bytes (u32 max)
- Entry names must be valid UTF-8
- Names may contain forward slashes to represent directory structure

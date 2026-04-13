# crc-verifier

Archive integrity verification tool for ARCV format archives.
Built with standard CRC-32 checksums for data integrity verification.

## Usage

```
crc-verifier [OPTIONS] [ARCHIVE]

Options:
  -a, --archive <PATH>   Archive file (default: /app/data/test.archive)
  -o, --output <PATH>    Results file (default: /app/data/results.json)
  -f, --format <FMT>     Output: json or csv (default: json)
  -h, --help             Show help
```

## Format

See `docs/format.md` for the ARCV archive format specification.

## Building

```
cargo build --release
```

Binary is placed at `target/release/crc-verifier`.

# Troubleshooting

## "invalid archive magic"

The file does not start with the expected `ARCV` header bytes.
Check that the file path is correct and the file is not truncated.

## "unsupported archive version"

The archive was created with a newer version of the format.
Only version 1 archives are supported.

## "unexpected end of file"

The archive is truncated or an entry header declares more data
than exists in the file.

## All entries show FAIL

If every entry in a known-good archive reports FAIL, the
checksum computation may not match the parameters used when
the archive was created. Verify the tool is using the same
polynomial and byte order documented in `format.md`.

## Performance

The CRC computation uses a 256-entry lookup table which is
rebuilt on each invocation. For very large archives this could
be optimized by caching the table or using hardware-accelerated
CRC instructions, but for typical use the overhead is negligible.

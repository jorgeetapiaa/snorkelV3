# Changelog

## v0.3.1 (2024-11-15)
- Added CSV output format option
- Fixed padding calculation for entries with data_length = 0

## v0.3.0 (2024-10-02)
- Refactored CRC module to use lookup table
- Added big-endian checksum reading per format spec
- Improved error messages for truncated archives

## v0.2.0 (2024-08-19)
- Split monolithic code into modules
- Added JSON output with per-entry details
- Added --help flag

## v0.1.0 (2024-07-01)
- Initial implementation
- Basic archive parsing and checksum verification

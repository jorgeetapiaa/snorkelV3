We have an archive integrity checker at `/app/crc-verifier` (Rust project, source in `/app/src/`). It reads `/app/data/test.archive`, computes a CRC-32 checksum for each entry, compares against the stored checksum, and writes per-entry results to `/app/data/results.json`.

Problem: every single entry comes back as FAIL, including ones we know are intact. Our archiver follows the format spec at `/app/docs/format.md`, so the stored checksums are correct. Something about how the verifier computes its checksums doesn't line up with how the archive was written.

Out of 6 entries in the test archive, 4 are intact and 2 are genuinely corrupted (data modified post-archiving). Fix the verifier so those 4 good entries report PASS and the 2 bad ones report FAIL. Output goes to `/app/data/results.json` as a JSON array, one object per entry with at least `entry_name` (string), `status` ("PASS" or "FAIL"), and `data_length` (integer).

The intervals from the prior step are in /app/output/m2.json. For each interval there, the elevation does not sit on a single coil-residual stream; it sits on a specific pair of streams that move together inside the interval. Four such pairs cover the eight streams, and the same four pairs persist across every interval and every shard. The pairs in /app/data/shard_config.json are stale; derive them from what actually moves together.

Sort the four pairs ascending by smaller stream id; the first is code 0, the second code 1, the third code 2, the fourth code 3.

A small labeled practice corpus sits at /app/data/practice/. It is a single shard with four short intervals where exactly one canonical pair co-elevates per interval. The expected pair_code for each practice interval is in /app/data/practice/manifest.txt. Run your derivation against the practice file first and confirm it returns the listed codes before applying to the full corpus.

Write /app/output/m3.json with one key bundle_c_digest, the 64-character lowercase hex digest sha256sum prints for the canonical commitment over comma-separated shard_id,start_step,pair_code triples for every interval, sorted ascending by shard_id then start_step, one triple per line, one trailing newline; hash the raw ASCII bytes.

Use Go.

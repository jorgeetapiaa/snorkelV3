#!/usr/bin/env python3
"""Create Level 5 additional data files."""

from pathlib import Path

data_dir = Path("/app/data")
data_dir.mkdir(parents=True, exist_ok=True)

time_salt_algo = """Time-based salt computation algorithm:
1. Take the Unix timestamp (integer)
2. Convert to hexadecimal string
3. Take first 8 characters as salt
4. If timestamp is even, reverse the salt
5. Example: timestamp 1698765432 -> hex: 653f8e78 -> salt: 653f8e78 (if odd) or 878e3f65 (if even)
"""
with open(data_dir / "time_salt_algo.txt", "w") as f:
    f.write(time_salt_algo)

mask_patterns = """?d?d?l?l?d:2 digits, 2 lowercase letters, 1 digit
?l?d?d?l:1 lowercase letter, 2 digits, 1 lowercase letter
?d?l?l?d?d:1 digit, 2 lowercase letters, 2 digits
"""
with open(data_dir / "mask_patterns.txt", "w") as f:
    f.write(mask_patterns)

word_patterns = """[a-z]{4}[0-9]{2}:Generate all 4-letter lowercase words followed by 2 digits
[a-z]{3}[0-9]{3}:Generate all 3-letter lowercase words followed by 3 digits
"""
with open(data_dir / "word_patterns.txt", "w") as f:
    f.write(word_patterns)


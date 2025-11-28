#!/usr/bin/env python3
"""Create custom hash algorithm files for reverse engineering."""

import hashlib
from pathlib import Path
import py_compile

def custom_hash(password: bytes) -> bytes:
    """Custom hash: MD5 XOR SHA1(reversed)."""
    md5_hash = hashlib.md5(password).digest()
    reversed_pass = password[::-1]
    sha1_hash = hashlib.sha1(reversed_pass).digest()
    result = bytes(a ^ b for a, b in zip(md5_hash, sha1_hash[:16]))
    return result

algo_code = '''def custom_hash(password: bytes) -> bytes:
    import hashlib
    md5_hash = hashlib.md5(password).digest()
    reversed_pass = password[::-1]
    sha1_hash = hashlib.sha1(reversed_pass).digest()
    result = bytes(a ^ b for a, b in zip(md5_hash, sha1_hash[:16]))
    return result
'''

data_dir = Path("/app/data")
algo_file = data_dir / "hash_algo.py"
algo_file.parent.mkdir(parents=True, exist_ok=True)

with open(algo_file, 'w') as f:
    f.write(algo_code)

bytecode_file = data_dir / "hash_algo.bin"
py_compile.compile(str(algo_file), str(bytecode_file), doraise=True)


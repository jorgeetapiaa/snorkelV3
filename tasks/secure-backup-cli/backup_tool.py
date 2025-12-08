#!/usr/bin/env python3
"""
Simple backup tool that creates compressed tar archives.
"""

import argparse
import subprocess
import sys


def create_backup(source, compress, output):
    """Create a compressed tar archive from the source path."""

    # supported compression methods with their tar flags
    compressor_map = {
        "gzip": "z",
        "bzip2": "j",
        "xz": "J",
    }

    # get the compression flag, or use what user gave us
    if compress in compressor_map:
        compress_flag = compressor_map[compress]
    else:
        compress_flag = compress

    # build tar command with built-in compression
    # use tar's native compression flags for reliability
    cmd = f"tar -c{compress_flag}f {output} {source}"

    print(f"Running: {cmd}")

    try:
        result = subprocess.run(
            cmd, shell=True, cwd="/data", capture_output=True, text=True
        )

        if result.returncode == 0:
            print(f"Backup created: {output}")
            return 0
        else:
            print(f"Error: {result.stderr}", file=sys.stderr)
            return 1

    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        return 1


def main():
    parser = argparse.ArgumentParser(
        description="Backup tool - creates compressed tar archives"
    )

    parser.add_argument("--source", required=True, help="Source path to backup")

    parser.add_argument(
        "--compress", required=True, help="Compression method (gzip, bzip2, xz)"
    )

    parser.add_argument("--output", required=True, help="Output file path")

    args = parser.parse_args()

    exit_code = create_backup(args.source, args.compress, args.output)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

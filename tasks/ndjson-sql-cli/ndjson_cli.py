#!/usr/bin/env python3
"""
NDJSON CLI

A small command-line tool for working with NDJSON (newline-delimited JSON).

Usage examples:

  # Read from a file and echo to stdout
  python ndjson_cli.py input.ndjson

  # Read from stdin and echo to stdout
  cat input.ndjson | python ndjson_cli.py

  # Filter objects where field "status" == "ok"
  python ndjson_cli.py input.ndjson --filter-field status --filter-eq ok

  # Pretty-print as standard JSON array instead of NDJSON
  python ndjson_cli.py input.ndjson --pretty
"""

import sys
import json
import argparse
from typing import IO, Iterable, Any, Dict, Optional


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Process NDJSON (newline-delimited JSON) data."
    )

    parser.add_argument(
        "input",
        nargs="?",
        default="-",
        help="Input NDJSON file path, or '-' for stdin (default: '-')",
    )

    parser.add_argument(
        "--filter-field",
        help="Name of a top-level field to filter on (string key).",
    )
    parser.add_argument(
        "--filter-eq",
        help="Keep only objects where --filter-field equals this string value.",
    )

    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Output a pretty-printed JSON array instead of NDJSON lines.",
    )

    return parser.parse_args(list(argv) if argv is not None else None)


def open_input(path: str) -> IO[str]:
    """Open input file or return stdin if path == '-'."""
    if path == "-" or path == "":
        return sys.stdin
    try:
        return open(path, "r", encoding="utf-8")
    except OSError as exc:
        print(f"Error: could not open input file '{path}': {exc}", file=sys.stderr)
        sys.exit(1)


def iter_ndjson(stream: IO[str]) -> Iterable[Dict[str, Any]]:
    """
    Yield JSON objects from an NDJSON stream.
    Skips blank lines. Exits with error on invalid JSON.
    """
    for lineno, line in enumerate(stream, start=1):
        stripped = line.strip()
        if not stripped:
            continue  # skip empty lines

        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            print(
                f"Error: invalid JSON on line {lineno}: {exc}",
                file=sys.stderr,
            )
            sys.exit(2)

        if not isinstance(obj, dict):
            print(
                f"Error: line {lineno} is not a JSON object (expected dict).",
                file=sys.stderr,
            )
            sys.exit(2)

        yield obj


def apply_filter(
    items: Iterable[Dict[str, Any]],
    field: Optional[str],
    eq_value: Optional[str],
) -> Iterable[Dict[str, Any]]:
    """
    Filter objects by a given field/value if filter options are provided.
    If no filter-field is given, returns items unchanged.
    """
    if not field:
        yield from items
        return

    for obj in items:
        value = obj.get(field)
        if eq_value is None:
            # If no equality value is given, just keep objects where the field exists
            if value is not None:
                yield obj
        else:
            # Convert value to string for comparison to keep it simple
            if str(value) == eq_value:
                yield obj


def output_ndjson(items: Iterable[Dict[str, Any]], out: IO[str]) -> None:
    """Write items as NDJSON (one compact JSON object per line)."""
    for obj in items:
        out.write(json.dumps(obj, separators=(",", ":")) + "\n")


def output_pretty_json(items: Iterable[Dict[str, Any]], out: IO[str]) -> None:
    """Write items as a pretty-printed JSON array."""
    data = list(items)
    json.dump(data, out, indent=2, ensure_ascii=False)
    out.write("\n")


def main(argv: Optional[Iterable[str]] = None) -> int:
    args = parse_args(argv)

    # Open input
    stream = open_input(args.input)

    try:
        items = iter_ndjson(stream)
        items = apply_filter(items, args.filter_field, args.filter_eq)

        if args.pretty:
            output_pretty_json(items, sys.stdout)
        else:
            output_ndjson(items, sys.stdout)
    finally:
        # Don't close stdin (it may be shared), but close real files
        if stream is not sys.stdin:
            stream.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
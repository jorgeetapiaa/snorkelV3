"""
Minimal YAML loader used to avoid external dependencies.

Supports:
- mappings with scalar keys/values
- nested mappings
- sequences introduced with "- "
- scalar types: str, int, bool
Comments and blank lines are ignored.
"""

from __future__ import annotations

from typing import Any, List, Tuple


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _parse_scalar(text: str) -> Any:
    text = text.strip()
    if text.lower() == "true":
        return True
    if text.lower() == "false":
        return False
    if text.isdigit():
        try:
            return int(text)
        except ValueError:
            pass
    if (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'")):
        return text[1:-1]
    return text


def _next_significant(lines: List[str], idx: int) -> int:
    while idx < len(lines):
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        break
    return idx


def _parse_block(lines: List[str], idx: int, indent: int) -> Tuple[Any, int]:
    idx = _next_significant(lines, idx)
    if idx >= len(lines):
        return None, idx

    first_line = lines[idx]
    first_indent = _indent_of(first_line)
    if first_indent < indent:
        return None, idx

    if first_line.strip().startswith("- "):
        seq = []
        while idx < len(lines):
            idx = _next_significant(lines, idx)
            if idx >= len(lines):
                break
            line = lines[idx]
            cur_indent = _indent_of(line)
            if cur_indent < first_indent:
                break
            if not line.strip().startswith("- "):
                break

            content = line.strip()[2:]
            idx += 1

            if not content:
                val, idx = _parse_block(lines, idx, cur_indent + 2)
                seq.append(val)
            elif ":" in content:
                key, _, val_str = content.partition(":")
                item = {}
                key = key.strip()
                if val_str.strip():
                    item[key] = _parse_scalar(val_str)
                else:
                    nested, idx = _parse_block(lines, idx, cur_indent + 2)
                    item[key] = nested

                while True:
                    next_idx = _next_significant(lines, idx)
                    if next_idx >= len(lines):
                        idx = next_idx
                        break
                    next_line = lines[next_idx]
                    next_indent = _indent_of(next_line)
                    if next_indent < cur_indent:
                        idx = next_idx
                        break
                    if next_indent == cur_indent and next_line.strip().startswith("- "):
                        idx = next_idx
                        break
                    idx = next_idx + 1
                    k, _, v = next_line.strip().partition(":")
                    if v.strip():
                        item[k.strip()] = _parse_scalar(v)
                    else:
                        nested, idx = _parse_block(lines, idx, next_indent + 2)
                        item[k.strip()] = nested
                seq.append(item)
            else:
                seq.append(_parse_scalar(content))
        return seq, idx

    mapping = {}
    while idx < len(lines):
        idx = _next_significant(lines, idx)
        if idx >= len(lines):
            break
        line = lines[idx]
        cur_indent = _indent_of(line)
        if cur_indent < indent:
            break
        if cur_indent > indent:
            break
        key, _, val_str = line.strip().partition(":")
        idx += 1
        if val_str.strip():
            mapping[key.strip()] = _parse_scalar(val_str)
        else:
            nested, idx = _parse_block(lines, idx, cur_indent + 2)
            mapping[key.strip()] = nested
    return mapping, idx


def safe_load(stream: str) -> Any:
    if isinstance(stream, bytes):
        stream = stream.decode()
    lines = stream.splitlines()
    result, _ = _parse_block(lines, 0, 0)
    return result


__all__ = ["safe_load"]

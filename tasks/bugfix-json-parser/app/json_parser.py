# CANARY: REPLACED_BY_CI
import json
from pathlib import Path
from typing import Any, Dict


def flatten_json(data: Any, parent_key: str = "") -> Dict[str, Any]:
    """
    Buggy start-state implementation with subtle bugs:
    - Partially correct recursion but missing edge cases
    - Incomplete list handling
    - Missing collision detection
    - Incorrect empty string key handling
    - Missing special bracket notation handling
    - No sorting
    """
    flat: Dict[str, Any] = {}
    if isinstance(data, dict):
        if not data:  # Empty dict - correct
            return flat
        for k, v in data.items():
            # BUG: Missing proper handling for empty string keys
            # BUG: Missing special handling for keys starting with "["
            if parent_key:
                # BUG: Always adds dot, even when child key starts with "["
                new_key = f"{parent_key}.{k}"
            else:
                new_key = k
            
            if isinstance(v, dict):
                flat.update(flatten_json(v, new_key))
            elif isinstance(v, list):
                if not v:  # Empty list - correct
                    continue
                # BUG: Partially handles lists but doesn't recurse properly for nested structures
                for i, item in enumerate(v):
                    idx_key = f"{new_key}[{i}]"
                    if isinstance(item, (dict, list)):
                        flat.update(flatten_json(item, idx_key))
                    else:
                        # BUG: May overwrite keys without collision check
                        flat[idx_key] = item
            else:
                # BUG: May overwrite keys without collision check
                flat[new_key] = v
    elif isinstance(data, list):
        if not data:  # Empty list - correct
            return flat
        # BUG: Partially handles lists but doesn't handle top-level lists correctly
        for i, item in enumerate(data):
            if parent_key:
                idx_key = f"{parent_key}[{i}]"
            else:
                # BUG: Top-level list without parent key - incorrect handling
                idx_key = f"[{i}]"
            if isinstance(item, (dict, list)):
                flat.update(flatten_json(item, idx_key))
            else:
                flat[idx_key] = item
    else:
        # Primitive value
        if parent_key:
            flat[parent_key] = data
        # BUG: Top-level primitive without parent key - may skip or cause issues
    return flat


def main() -> None:
    # BUG: uses relative paths; should be absolute /data/input.json
    input_path = Path("data/input.json")
    output_path = Path("output/flattened.json")

    try:
        # BUG: No graceful handling for invalid JSON - may raise unhandled exception
        with input_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        # BUG: Exits with non-zero on file not found, but should handle gracefully
        return

    flattened = flatten_json(data)

    # BUG: No sorting - output is non-deterministic
    # BUG: May write partial content if errors occurred earlier (no atomic write)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        # BUG: Uses default separators (includes spaces), not compact format
        # BUG: No trailing newline
        json.dump(flattened, f, ensure_ascii=False)


if __name__ == "__main__":
    main()



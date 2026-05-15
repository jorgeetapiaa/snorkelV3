#!/bin/bash
set -euo pipefail

# Oracle solution script for the cyclic block rotation task.
# This script is used only by the task author or CI, not by the agent.
# It creates /app/rotate_solver.py, which the tests then exercise.

cd /app

cat > /app/rotate_solver.py << 'EOF'
#!/usr/bin/env python3
from __future__ import annotations
from collections import deque
import argparse
from pathlib import Path
import sys

# Canary string required by tests (anti-cheating measure)
CANARY_STRING = "TERMINUS_TASK_ROTATE_7d51b1c2"


def neighbors(s: str) -> list[str]:
    n = len(s)
    s_list = list(s)
    res: list[str] = []
    for i in range(n):
        for k in range(2, n - i + 1):  # k=1 is a no-op
            block = s_list[i : i + k]
            nb = s_list[:i] + block[1:] + block[:1] + s_list[i + k :]
            res.append("".join(nb))
    return res


def min_ops_bfs(S: str, T: str, limit: int = 7) -> int | None:
    if S == T:
        return 0
    q: deque[str] = deque([S])
    dist: dict[str, int] = {S: 0}
    while q:
        cur = q.popleft()
        d = dist[cur]
        if d == limit:
            continue
        for nb in neighbors(cur):
            if nb not in dist:
                nd = d + 1
                dist[nb] = nd
                if nb == T:
                    return nd
                q.append(nb)
    return None


def process_input_file(input_file: Path, output_dir: Path) -> tuple[int, int]:
    """Process a single input file and write corresponding output file.
    Returns (num_cases, num_impossible)."""
    try:
        lines = input_file.read_text().strip().splitlines()
        if not lines:
            return (0, 0)
        it = iter(lines)
        q = int(next(it))
        out_lines: list[str] = []
        num_impossible = 0
        
        for _ in range(q):
            n = int(next(it))
            s = next(it).strip()
            t = next(it).strip()
            if len(s) != n or len(t) != n:
                out_lines.append("-1")
                num_impossible += 1
                continue
            ans = min_ops_bfs(s, t, limit=7)
            if ans is None:
                out_lines.append("-1")
                num_impossible += 1
            else:
                out_lines.append(str(ans))
        
        # Write output file
        input_name = input_file.stem
        output_file = output_dir / f"output_{input_name}.txt"
        output_file.write_text("\n".join(out_lines) + "\n")
        
        return (q, num_impossible)
    except Exception:
        # Skip malformed files
        return (0, 0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Process string transformation test cases")
    parser.add_argument(
        "--input-dir",
        type=str,
        default="/app/input",
        help="Directory containing input files (default: /app/input)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="/app/output",
        help="Directory for output files (default: /app/output)",
    )
    args = parser.parse_args()
    
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    # Check input directory exists
    if not input_dir.exists():
        print(f"Error: Input directory {input_dir} does not exist", file=sys.stderr)
        sys.exit(1)
    
    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Find all .txt files in input directory, sorted lexicographically
    input_files = sorted(input_dir.glob("*.txt"))
    
    total_files = 0
    total_cases = 0
    total_impossible = 0
    
    # Process each input file
    for input_file in input_files:
        num_cases, num_impossible = process_input_file(input_file, output_dir)
        if num_cases > 0:
            total_files += 1
            total_cases += num_cases
            total_impossible += num_impossible
    
    # Write summary file
    summary_file = output_dir / "summary.txt"
    summary_file.write_text(f"{total_files}\n{total_cases}\n{total_impossible}\n")


if __name__ == "__main__":
    main()
EOF

chmod +x /app/rotate_solver.py

echo "Oracle script /app/rotate_solver.py created."

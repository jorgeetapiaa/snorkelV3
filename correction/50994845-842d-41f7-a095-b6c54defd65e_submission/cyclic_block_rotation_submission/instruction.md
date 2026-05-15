## Batch String Transformation Processor

You are working inside a container where the repository is mounted at `/app`. Your task is to implement a command-line tool that processes multiple string transformation test cases from input files, computes results, and writes outputs to specified directories.

The tool must handle file I/O operations, directory management, command-line argument parsing, and batch processing of test cases. The core computation involves finding the minimum number of **left cyclic block rotations** needed to transform strings, but the primary focus is on terminal and file system interactions.

All paths mentioned in this file are **absolute paths** inside the container filesystem.

---

## Problem Description

You must implement a program that, given two strings `S` and `T` of equal length `N` (`1 ≤ N ≤ 2000`), computes the **minimum** number of allowed operations required to transform `S` into `T`.

### Allowed Operation: Left Cyclic Block Rotation

In one operation, you:

- Choose an index `i` (1-based) and a block size `k` with `1 ≤ k ≤ N - i + 1`.
- Consider the substring `S[i .. i + k - 1]`.
- Perform a **left cyclic rotation** on that substring: the first character of the block moves to the end of the block, and all other characters shift one position to the left.

Formally, if the chosen block is `x1 x2 ... xk`, after the operation it becomes `x2 x3 ... xk x1`.

This whole action counts as **one operation**, regardless of the value of `k`. You may apply operations any number of times (including zero).

If it is impossible to transform `S` into `T` using any sequence of operations, your program must output `-1`.

---

## Required Program Behavior

You must create an executable program at `/app/rotate_solver.py` (a Python script) that processes test cases from input files and writes results to output files.

### Command-Line Interface

The program must accept command-line arguments:

```bash
python /app/rotate_solver.py --input-dir <input_dir> --output-dir <output_dir>
```

- `--input-dir`: Path to directory containing input files (default: `/app/input`)
- `--output-dir`: Path to directory where output files should be written (default: `/app/output`)

### File System Operations

1. **Input directory handling**
   - Read all `.txt` files from the input directory (in lexicographic order by filename)
   - Each input file contains test cases in the following format:
     - First line: integer `Q` (number of test cases in this file)
     - For each test case:
       - Line 1: integer `N` (`1 ≤ N ≤ 2000`)
       - Line 2: string `S` of length `N`
       - Line 3: string `T` of length `N`

2. **Output directory handling**
   - Create the output directory if it does not exist
   - For each input file `input_<name>.txt`, create a corresponding output file `output_<name>.txt`
   - Each output file must contain exactly `Q` lines (one integer per test case):
     - The minimum number of operations required to transform `S` into `T`, or `-1` if impossible

3. **Summary report**
   - After processing all files, create `/app/output/summary.txt` containing:
     - Line 1: Total number of input files processed
     - Line 2: Total number of test cases processed
     - Line 3: Number of test cases that returned `-1` (impossible)

4. **Error handling**
   - If the input directory does not exist, print an error message to stderr and exit with code 1
   - If an input file is malformed, skip it and continue processing other files
   - You may assume valid input files follow the format above

5. **Determinism**
   - The program must be fully deterministic: running it multiple times on the same inputs must produce the same outputs

---

## Required Files and Locations

Your solution must create and/or update the following files at the given absolute paths:

- `/app/rotate_solver.py`
  - A Python 3 script with command-line argument parsing
  - Must be executable (`#!/usr/bin/env python3` shebang recommended) or invocable via `python /app/rotate_solver.py`
  - Implements the behavior described in **Required Program Behavior**
  - Must handle file I/O, directory creation, and batch processing

- `/app/output/` directory
  - Created by your program if it doesn't exist
  - Contains output files: `output_<name>.txt` for each input file processed
  - Contains summary file: `summary.txt` with processing statistics

- `/app/output.txt` (legacy compatibility)
  - The test harness may redirect stdout to this file for some tests
  - Your program should write results to files in `/app/output/` directory, but may also write to stdout for compatibility

You **must not** write any other auxiliary files outside of `/app` (e.g., do not write to `/logs` or root directories).

---

## Data and Output Schema

### Input File Format

Each input file in the input directory must follow this schema:

- Encoding: UTF-8
- Line 1: Integer `Q` (number of test cases)
- For each test case (repeated `Q` times):
  - Line 1: Integer `N` (`1 ≤ N ≤ 2000`)
  - Line 2: String `S` (exactly `N` characters, no spaces)
  - Line 3: String `T` (exactly `N` characters, no spaces)

### Output File Format

Each output file `output_<name>.txt` must follow this schema:

- Encoding: UTF-8
- Exactly `Q` non-empty lines (one per test case, in order)
- Each line contains a single integer:
  - Base-10 integer without leading plus sign
  - No leading or trailing spaces
  - No extra characters on the line
- Lines are terminated by a single newline character (`\n`)

### Summary File Format

The file `/app/output/summary.txt` must contain:

- Line 1: Integer (total number of input files processed)
- Line 2: Integer (total number of test cases processed)
- Line 3: Integer (number of test cases that returned `-1`)

---

## Testing Contract

The test runner will:

1. Build the Docker image defined in `/environment/Dockerfile`.
2. Mount the task directory at `/app`.
3. Run `/tests/test.sh`, which in turn:
   - Installs and uses `uv` to run `pytest` on `/tests/test_outputs.py`.
4. The tests in `/tests/test_outputs.py` will:
   - Create input files in `/app/input/` directory with test cases
   - Run `/app/rotate_solver.py` with appropriate command-line arguments
   - Verify:
     - That `/app/output/` directory exists and contains expected output files
     - That output files follow the output schema
     - That for a set of non-trivial hidden test cases, each result equals the correct minimum number of operations (or `-1` when appropriate)
     - That `/app/output/summary.txt` exists and contains correct statistics
     - That a special canary string `TERMINUS_TASK_ROTATE_7d51b1c2` appears somewhere in `/app/rotate_solver.py` (for anti-cheating)

Your implementation must pass all these tests.

---

## Requirements Summary

- **Language and location**
  - Implement your solution in Python 3 as `/app/rotate_solver.py`.

- **Command-line interface**
  - Accept `--input-dir` and `--output-dir` arguments (with defaults)
  - Parse arguments using `argparse` or similar

- **File system operations**
  - Read all `.txt` files from the input directory
  - Create output directory if it doesn't exist
  - Write output files for each input file processed
  - Create summary file with processing statistics

- **Input handling**
  - Process multiple input files from a directory
  - Parse each file format: `Q`, then for each case: `N`, `S`, `T`

- **Core computation (sub-component)**
  - For each test case, compute the exact minimum number of left cyclic block rotations needed to transform `S` into `T`, or output `-1` if impossible.

- **Output format**
  - Write one output file per input file in `/app/output/` directory
  - Each output file contains one integer per test case (one per line)
  - Create `/app/output/summary.txt` with processing statistics

- **Determinism and robustness**
  - Program behavior must be deterministic
  - Handle missing directories gracefully (create output dir, error on missing input dir)
  - Process files in lexicographic order

Meeting all these requirements is necessary for your solution to be accepted by the automated verifier.


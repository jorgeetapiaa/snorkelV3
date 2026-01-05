# Undersea Lab Escape Room

## Objective

Automate playing the provided `/app/undersea_lab` escape room by navigating flooded chambers, rerouting power via puzzles, and decrypting logs to restore airlock controls. Upon solving all six interdependent puzzles, extract the final exit code and write it to `/app/answer.txt`.

## The Game

The game file is located at `/app/undersea_lab`. Read and analyze the source code to understand how the undersea lab works.

You are trapped in an undersea research laboratory. The facility has flooded chambers, power failures, and encrypted logs. You must solve six interdependent puzzles to escape.

## Constraints

- The game file `/app/undersea_lab` MUST NOT be modified (integrity is verified)
- Your solution must be automated and complete all puzzles
- Use `LAB_SEED=12345` for deterministic testing (if your solution uses any randomness)
- You have a maximum of 200 turns to complete all puzzles
- Each action (movement, puzzle solving) consumes 1 turn
- Some puzzles may have multiple valid solutions - the exit code depends on which solution you use

## Output Requirements

You must create TWO files:

1. `/app/answer.txt` - The final exit code extracted after solving all six puzzles (numeric or alphanumeric code)
2. `/app/commands.txt` - Game commands (one per line) that successfully solve all six puzzles and extract the exit code

## Discovery

Study the game source code at `/app/undersea_lab` to determine:

- How to navigate between chambers (connections may vary by seed)
- How to solve the power routing puzzle (multiple valid sequences may exist)
- How to decrypt the encrypted log files (cipher type and key vary by seed)
- How to solve the logic sequence puzzle (pattern type varies by seed)
- How to navigate through flooded chambers
- How to restore airlock controls (code varies by seed)
- How to extract the final exit code (formula combines all puzzle solutions)
- What hidden dependencies exist (some puzzles require exploration first)

## Game Mechanics

The game features:

- **Multiple Chambers**: Control Room, Power Station, Archive, Flooded Corridor, Airlock, Exit Chamber
- **Turn System**: Each action consumes 1 turn. You have 200 turns maximum to escape.
- **Pressure System**: As turns increase, pressure builds. High pressure may affect puzzle difficulty.
- **Power Routing Puzzle**: Connect power circuits to restore power and drain flooded areas. Multiple valid sequences may exist.
- **Cipher Decryption**: Decode encrypted log files to reveal airlock codes. Cipher type and parameters vary by seed.
- **Logic Sequence**: Solve number/pattern sequences to unlock areas. Pattern type (geometric, Fibonacci, prime, etc.) varies by seed.
- **Flooded Navigation**: Navigate through flooded chambers after power is restored.
- **Airlock Restoration**: Use decrypted codes to restore airlock controls. The code varies by seed.
- **Exit Code Extraction**: Combine all puzzle solutions to generate the final exit code. The formula is seed-dependent.
- **Hidden Dependencies**: Some puzzles require exploration or solving other puzzles first. The exact dependencies must be discovered.

## Commands

The game accepts the following commands:

- `go <direction>` - Move between chambers (north, south, east, west, up, down)
- `examine <object>` - Examine objects in current chamber
- `route power <sequence>` - Solve power routing puzzle (connect nodes in sequence)
- `decrypt <ciphertext> <key>` - Decrypt log files using cipher key
- `solve sequence <answer>` - Solve logic sequence puzzle
- `restore airlock <code>` - Restore airlock using decrypted code
- `extract code` - Generate final exit code (requires all puzzles solved)
- `status` - Show current game state
- `help` - Show available commands

## Success Criteria

Your solution will be tested to ensure:

- The answer file exists and contains the correct exit code
- The commands file exists with valid game commands
- The commands actually work when played through the game
- All six puzzles are solved (verified by game output messages)
- The exit code format is valid (numeric or alphanumeric)
- The game file was not modified
- The solution demonstrates understanding of all puzzle mechanics


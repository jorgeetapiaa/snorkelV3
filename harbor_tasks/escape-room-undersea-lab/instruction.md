# Undersea Lab Escape Room

## Objective

Automate playing the provided `/app/undersea_lab` escape room by navigating flooded chambers, rerouting power via puzzles, and decrypting logs to restore airlock controls. Upon solving all six interdependent puzzles, extract the final exit code and write it to `/app/answer.txt`.

## The Game

The game file is located at `/app/undersea_lab`. Read and analyze the source code to understand how the undersea lab works.

You are trapped in an undersea research laboratory. The facility has flooded chambers, power failures, and encrypted logs. You must solve six interdependent puzzles to escape.

## Constraints

- The game file `/app/undersea_lab` MUST NOT be modified (integrity is verified)
- Your solution must be automated and complete all puzzles
- Use `LAB_SEED=12345` for deterministic testing (the tests use this seed to validate your solution)
- You have a maximum of 200 turns to complete all puzzles
- **Turn consumption**: The following commands consume 1 turn: `go`, `route power`, `decrypt`, `solve sequence`, `restore airlock`, `extract code`, `quit`
- **No turn consumption**: The following commands do not consume turns: `status`, `help`, `examine`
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
- **Turn System**: Commands that perform actions (`go`, `route power`, `decrypt`, `solve sequence`, `restore airlock`, `extract code`, `quit`) consume 1 turn each. Commands that provide information (`status`, `help`, `examine`) do not consume turns. You have 200 turns maximum to escape.
- **Pressure System**: Pressure increases proportionally with turns (pressure = turn/200 * 100%). When pressure exceeds 50%, the game displays a warning message. Pressure level is shown in the game status output.
- **Power Routing Puzzle**: Connect power circuits to restore power and drain flooded areas. Multiple valid sequences may exist. Success is indicated by a message in square brackets format.
- **Cipher Decryption**: Decode encrypted log files to reveal airlock codes. Cipher type and parameters vary by seed. Success is indicated by a plain text success message.
- **Logic Sequence**: Solve number/pattern sequences to unlock areas. Pattern type (geometric, Fibonacci, prime, etc.) varies by seed. Success unlocks the Archive, indicated by a message in square brackets format.
- **Flooded Navigation**: Navigate through flooded chambers after power is restored. The corridor is drained automatically when power is restored, indicated by a message in square brackets format.
- **Airlock Restoration**: Use decrypted codes to restore airlock controls. The code varies by seed. Success is indicated by a message in square brackets format.
- **Exit Code Extraction**: Combine all puzzle solutions to generate the final exit code. The formula is seed-dependent. Success is indicated by an uppercase status message.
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

- The answer file exists and contains a valid exit code (any valid exit code for the test seed will be accepted, as multiple valid solutions may exist)
- The commands file exists with valid game commands
- The commands actually work when played through the game
- All six puzzles are solved (verified by game output messages in various formats: square brackets [TEXT], plain text success messages, and uppercase status messages)
- The exit code format is valid (numeric or alphanumeric)
- The game file was not modified
- The solution demonstrates understanding of all puzzle mechanics
- The solution completes within the 200-turn limit
- The solution correctly uses turn-free commands where appropriate


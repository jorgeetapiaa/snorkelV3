# Temple Escape: Interactive Escape Room Simulator

## Objective

Build a Python interactive escape-room simulator at `/app/temple_escape.py` featuring four themed chambers (Cipher, Lab, Vault, Garden) with coordinate-based navigation, rotating cipher discs, and decoding puzzles. The simulator must accept strict commands and output JSON state after each move.

## Solution Requirements

### File Location and Structure

Your implementation must be saved at `/app/temple_escape.py` and must be executable as an interactive command-line program.

### Game Overview

You are trapped in an ancient temple with four interconnected chambers. Each chamber is a grid-based room where you navigate using coordinates. You can solve puzzles, decode messages, and rotate cipher discs.

### Coordinate-Based Navigation System

- **Room Dimensions**: Each chamber has a grid-based layout:
  - Cipher: 5×5 grid (coordinates 0-4 for both x and y)
  - Lab: 6×6 grid (coordinates 0-5 for both x and y)
  - Vault: 7×7 grid (coordinates 0-6 for both x and y)
  - Garden: 5×5 grid (coordinates 0-4 for both x and y)

- **Player Position**: Player starts at (2, 2) in the Cipher room. Position is tracked as (x, y) coordinates within the current room.

- **Movement**: 
  - `go up` - move one square up (y decreases by 1)
  - `go down` - move one square down (y increases by 1)
  - `go left` - move one square left (x decreases by 1)
  - `go right` - move one square right (x increases by 1)
  - `go to <x> <y>` - move directly to specified coordinates (if valid)
  - Movement is blocked if coordinates are outside room boundaries

- **Doors**: Located at specific coordinates in each room and represented in the game state:
  - Cipher → Lab: Door at (0, 2) in Cipher room (unlocks when Cipher disc reaches position 7)
  - Lab → Vault: Door at (5, 3) in Lab room (unlocks when Lab disc reaches position 5)
  - Vault → Garden: Door at (0, 3) in Vault room (unlocks when Vault disc reaches position 9)
  - Garden → Exit: Door at (4, 4) in Garden room (unlocks when Garden disc reaches position 11)
- Doors start in "locked" status and change to "unlocked" when their corresponding disc reaches its target position

### Commands

The simulator must accept the following commands (case-insensitive):

1. **`go <direction>`** - Move one square in the specified direction (up/down/left/right)
2. **`go to <x> <y>`** - Move to specific coordinates
3. **`examine <object>`** - Examine an object at your current position (e.g., "examine tablet", "examine disc")
4. **`decode <text> <method>`** - Decode text using specified method:
   - `caesar <shift>` - Caesar cipher with shift value (e.g., "decode HELLO caesar 3")
   - `vigenere <key>` - Vigenère cipher with key (e.g., "decode WORLD vigenere KEY")
   - `binary` - Convert binary string to text (e.g., "decode 01001000 binary")
5. **`rotate <disc_name> <positions>`** - Rotate a cipher disc by specified positions (e.g., "rotate cipher_disc 3")
6. **`inventory`** - Display current inventory
7. **`wait`** - Pass turn (advances time, consumes one move)
8. **`status`** - Show current game status (same as JSON output but human-readable)

### Game Mechanics

#### Move Limit

- The game has a maximum of **80 moves**
- When the player reaches 80 moves, the game status changes to "failed"
- `time_remaining` is calculated as `max_moves - moves` where `max_moves = 80`
- The game starts with `time_remaining = 80` and `moves = 0`

#### Rotating Cipher Discs

- Each room has a cipher disc at a specific coordinate:
  - Cipher room: disc at (2, 2)
  - Lab room: disc at (3, 3)
  - Vault room: disc at (3, 3)
  - Garden room: disc at (2, 2)

- Discs have a current position (0-11, representing 12 positions like a clock) and a **target position**
- **Disc target positions** (must be implemented exactly as specified):
  - Cipher disc: target position = 7
  - Lab disc: target position = 5
  - Vault disc: target position = 9
  - Garden disc: target position = 11
- You must be at the disc's coordinates to rotate it
- Discs can be rotated by a specified number of positions (wrapping around from 11 to 0)
- **Door Unlocking**: Each door is associated with a disc. When a disc's current position matches its target position, the corresponding door unlocks:
  - Cipher disc at target (7) → unlocks Cipher_to_Lab door
  - Lab disc at target (5) → unlocks Lab_to_Vault door
  - Vault disc at target (9) → unlocks Vault_to_Garden door
  - Garden disc at target (11) → unlocks Garden_to_Exit door
- Doors remain locked if their disc is not at the target position

#### Decoding Puzzles

The game includes three types of decoding commands that accept the specified parameters:
- Caesar cipher: "decode <text> caesar <shift>"
- Vigenère cipher: "decode <text> vigenere <key>"
- Binary decoding: "decode <binary_string> binary"

#### Objects

- Objects are located at specific coordinates in each room
- You must be at the object's coordinates to examine it

### JSON State Output

After each command, the program must output a JSON object to stdout with the following structure:

```json
{
  "current_room": "Cipher",
  "position": {"x": 2, "y": 2},
  "room_dimensions": {"width": 5, "height": 5},
  "moves": 5,
  "time_remaining": 75,
  "inventory": ["key_fragment_1", "decoded_clue_1"],
  "discs": {
    "Cipher": {"position": 3, "target": 7, "location": {"x": 2, "y": 2}},
    "Lab": {"position": 0, "target": 5, "location": {"x": 3, "y": 3}},
    "Vault": {"position": 0, "target": 9, "location": {"x": 3, "y": 3}},
    "Garden": {"position": 0, "target": 11, "location": {"x": 2, "y": 2}}
  },
  "doors": {
    "Cipher_to_Lab": {"status": "locked", "location": {"x": 0, "y": 2}, "room": "Cipher"},
    "Lab_to_Vault": {"status": "locked", "location": {"x": 5, "y": 3}, "room": "Lab"},
    "Vault_to_Garden": {"status": "locked", "location": {"x": 0, "y": 3}, "room": "Vault"},
    "Garden_to_Exit": {"status": "locked", "location": {"x": 4, "y": 4}, "room": "Garden"}
  },
  "objects": {
    "Cipher": [
      {"name": "ancient_tablet", "location": {"x": 4, "y": 4}, "description": "A tablet with strange symbols"},
      {"name": "cipher_disc", "location": {"x": 2, "y": 2}, "description": "A rotating disc with 12 positions"}
    ],
    "Lab": [
      {"name": "chemical_notes", "location": {"x": 1, "y": 1}, "description": "Notes about chemical formulas"},
      {"name": "lab_disc", "location": {"x": 3, "y": 3}, "description": "A rotating disc with 12 positions"}
    ]
  },
  "clues_found": ["clue_1", "clue_2"],
  "status": "playing",
  "message": "You examine the ancient tablet. It shows: 'Rotate to position 7'"
}
```

**JSON Field Descriptions:**
- `current_room`: Name of current room (string)
- `position`: Current coordinates as `{"x": int, "y": int}`
- `room_dimensions`: Width and height of current room
- `moves`: Number of moves taken so far (integer)
- `time_remaining`: Moves remaining (calculated as max_moves - moves, where max_moves = 80)
- `inventory`: List of items/clues collected (list of strings)
- `discs`: Dictionary mapping room names to disc state (position, target, location)
- `doors`: Dictionary mapping door names to door state (status, location, room)
- `objects`: Dictionary mapping room names to lists of objects with name, location, description
- `clues_found`: List of clue identifiers found (list of strings)
- `status`: Game status - "playing", "escaped", "failed", or "error"
- `message`: Optional message describing the result of the last command (string)

### Error Handling

- Invalid commands should return JSON with `"status": "error"` and `"message"` describing the error
- Movement outside room boundaries should be rejected
- The JSON output must always be valid JSON, even on errors

### Implementation Constraints

- The program must read commands from stdin line by line
- After each command, output exactly one JSON object to stdout
- The program should continue running and processing commands
- All coordinates are zero-indexed (0 to width-1, 0 to height-1)
- Disc positions wrap around (position 11 + 1 = position 0)

### Example Game Flow

1. Start at (2, 2) in Cipher room
2. Move to (4, 4) to examine ancient_tablet
3. Use decode command with Caesar cipher
4. Move to (2, 2) to access cipher_disc
5. Rotate disc by specified positions
6. Check inventory to see collected items

### Success Criteria

Your implementation will be tested to ensure:
- All commands work correctly and return valid JSON
- Coordinate-based navigation functions properly
- Movement boundaries are enforced
- Decoding commands accept the required parameters
- Disc rotation mechanics function correctly
- JSON output is always valid and complete with all required fields
- Error handling works for invalid inputs
- Objects can be examined when at correct coordinates
- Doors are present in the JSON state with correct locations


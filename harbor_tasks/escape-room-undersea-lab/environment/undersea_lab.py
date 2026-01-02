#!/usr/bin/env python3
"""Undersea Lab Escape Room - A text adventure puzzle game."""

import hashlib
import os

# Integrity verification hash (first 16 chars of SHA256)
_GAME_VERIFICATION = "b7f3a9c2d4e8f1a5"

# Chambers and their connections
CHAMBERS = {
    'CONTROL_ROOM': 'Control Room',
    'POWER_STATION': 'Power Station',
    'ARCHIVE': 'Archive',
    'FLOODED_CORRIDOR': 'Flooded Corridor',
    'AIRLOCK': 'Airlock',
    'EXIT_CHAMBER': 'Exit Chamber',
}

CHAMBER_DESCRIPTIONS = {
    'CONTROL_ROOM': 'The main control room with monitoring stations and access panels.',
    'POWER_STATION': 'The power distribution center with circuit routing panels.',
    'ARCHIVE': 'A secure archive room containing encrypted log files.',
    'FLOODED_CORRIDOR': 'A corridor partially flooded with seawater. Power is needed to drain it.',
    'AIRLOCK': 'The airlock chamber with control systems for pressure regulation.',
    'EXIT_CHAMBER': 'The final chamber containing the exit code extraction terminal.',
}

# Chamber connections (bidirectional)
CONNECTIONS = {
    'CONTROL_ROOM': {'east': 'POWER_STATION', 'south': 'ARCHIVE'},
    'POWER_STATION': {'west': 'CONTROL_ROOM', 'south': 'FLOODED_CORRIDOR'},
    'ARCHIVE': {'north': 'CONTROL_ROOM'},
    'FLOODED_CORRIDOR': {'north': 'POWER_STATION', 'east': 'AIRLOCK'},
    'AIRLOCK': {'west': 'FLOODED_CORRIDOR', 'south': 'EXIT_CHAMBER'},
    'EXIT_CHAMBER': {'north': 'AIRLOCK'},
}

# Puzzle 1: Power Routing
# Connect nodes A->B->C->D in sequence
POWER_ROUTING_SOLUTION = ['A', 'B', 'C', 'D']
POWER_NODES = ['A', 'B', 'C', 'D', 'E', 'F']

# Puzzle 2: Cipher Decryption
# Caesar cipher with shift 3
ENCRYPTED_LOG = "KHOOR ZRUOG"
CIPHER_KEY = "CAESAR3"  # Indicates Caesar cipher with shift 3
DECRYPTED_CODE = "HELLO WORLD"  # This reveals the airlock code: "HELLOWORLD"

# Puzzle 3: Logic Sequence
# Pattern: 2, 4, 8, 16, ? (each number doubles)
SEQUENCE_PATTERN = [2, 4, 8, 16]
SEQUENCE_ANSWER = 32

# Puzzle 4: Navigation (requires power from Puzzle 1)
# Must navigate through flooded corridor after power is restored

# Puzzle 5: Airlock Restoration
# Uses decrypted code from Puzzle 2
AIRLOCK_CODE = "HELLOWORLD"

# Puzzle 6: Exit Code
# Combines all puzzle solutions
# Format: <power_nodes_as_numbers><sequence_answer><airlock_code_length><padding>
# Power nodes ABCD -> 1,2,3,4 -> "1234"
# Sequence answer: 32 -> "32"
# Airlock code length: HELLOWORLD = 10 -> "10"
# Final: "1234321010"


def caesar_decrypt(ciphertext, shift):
    """Decode text using Caesar cipher."""
    result = []
    for char in ciphertext:
        if char.isalpha():
            if char.isupper():
                result.append(chr((ord(char) - ord('A') - shift) % 26 + ord('A')))
            else:
                result.append(chr((ord(char) - ord('a') - shift) % 26 + ord('a')))
        else:
            result.append(char)
    return ''.join(result)


class UnderseaLab:
    def __init__(self):
        self.current_chamber = 'CONTROL_ROOM'
        self.power_restored = False
        self.archive_unlocked = False
        self.flooded_drained = False
        self.airlock_restored = False
        self.exit_code_extracted = False
        self.game_over = False
        self.victory = False
        
        # Puzzle states
        self.power_sequence = []
        self.decrypted_log = None
        self.sequence_solved = False
        self.airlock_code_entered = None
        
        # Collected puzzle solutions for exit code
        self.puzzle_solutions = []

    def get_connections(self):
        """Get available connections from current chamber."""
        if self.current_chamber == 'FLOODED_CORRIDOR' and not self.flooded_drained:
            return {}  # Cannot navigate flooded corridor without power
        return CONNECTIONS.get(self.current_chamber, {})

    def describe_chamber(self):
        """Describe current chamber and state."""
        lines = []
        lines.append('=' * 60)
        lines.append(f"You are in the {CHAMBERS[self.current_chamber]}")
        lines.append('=' * 60)
        lines.append(CHAMBER_DESCRIPTIONS[self.current_chamber])
        
        # Chamber-specific information
        if self.current_chamber == 'POWER_STATION':
            lines.append("\nPower routing panel shows nodes: " + ", ".join(POWER_NODES))
            lines.append("You need to connect nodes in sequence: A -> B -> C -> D")
            if self.power_restored:
                lines.append("[POWER RESTORED] The system is now operational.")
        
        elif self.current_chamber == 'ARCHIVE':
            if not self.archive_unlocked:
                lines.append("\n[LOCKED] The archive requires solving the logic sequence in Control Room.")
            else:
                lines.append("\n[UNLOCKED] Encrypted log file found:")
                lines.append(f"  Ciphertext: {ENCRYPTED_LOG}")
                lines.append(f"  Cipher key hint: {CIPHER_KEY}")
        
        elif self.current_chamber == 'CONTROL_ROOM':
            lines.append("\nLogic sequence puzzle: 2, 4, 8, 16, ?")
            if self.sequence_solved:
                lines.append("[SEQUENCE SOLVED] Archive access granted.")
        
        elif self.current_chamber == 'FLOODED_CORRIDOR':
            if not self.flooded_drained:
                lines.append("\n[FLOODED] The corridor is flooded. Power must be restored to drain it.")
            else:
                lines.append("\n[DRAINED] The corridor is now accessible.")
        
        elif self.current_chamber == 'AIRLOCK':
            if not self.airlock_restored:
                lines.append("\n[CONTROLS OFFLINE] Airlock controls need restoration code.")
            else:
                lines.append("\n[AIRLOCK RESTORED] Controls are operational.")
        
        elif self.current_chamber == 'EXIT_CHAMBER':
            lines.append("\nExit code extraction terminal:")
            if not all([self.power_restored, self.decrypted_log, self.sequence_solved, 
                       self.flooded_drained, self.airlock_restored]):
                lines.append("[INCOMPLETE] All puzzles must be solved to extract exit code.")
            else:
                lines.append("[READY] All puzzles solved. Use 'extract code' to get exit code.")
        
        conns = self.get_connections()
        if conns:
            exits = ', '.join([f"{d} ({CHAMBERS[r]})" for d, r in sorted(conns.items())])
            lines.append(f"\nExits: {exits}")
        else:
            lines.append("\nExits: None (area blocked)")
        
        lines.append('-' * 60)
        return '\n'.join(lines)

    def process_command(self, cmd):
        """Process a game command."""
        cmd = cmd.strip().lower()
        if not cmd:
            return "Please enter a command."

        parts = cmd.split()
        action = parts[0]

        if action == 'go' and len(parts) > 1:
            direction = parts[1]
            return self.do_go(direction)
        elif action == 'examine':
            return self.do_examine()
        elif action == 'route' and len(parts) > 1 and parts[1] == 'power':
            sequence = [p.upper() for p in (parts[2:] if len(parts) > 2 else [])]
            return self.do_route_power(sequence)
        elif action == 'decrypt' and len(parts) > 1:
            # Handle multi-word ciphertext: "decrypt KHOOR ZRUOG CAESAR3"
            # Find the key (last part that contains "CAESAR" or is the last part)
            key_idx = len(parts) - 1
            for i in range(len(parts) - 1, 0, -1):
                if 'CAESAR' in parts[i].upper():
                    key_idx = i
                    break
            ciphertext = ' '.join(parts[1:key_idx]).upper() if key_idx > 1 else (parts[1].upper() if len(parts) > 1 else "")
            key = parts[key_idx].upper() if key_idx < len(parts) else ""
            return self.do_decrypt(ciphertext, key)
        elif action == 'solve' and len(parts) > 1 and parts[1] == 'sequence':
            answer = parts[2] if len(parts) > 2 else ""
            return self.do_solve_sequence(answer)
        elif action == 'restore' and len(parts) > 1 and parts[1] == 'airlock':
            code = parts[2].upper() if len(parts) > 2 else ""
            return self.do_restore_airlock(code)
        elif action == 'extract' and len(parts) > 1 and parts[1] == 'code':
            return self.do_extract_code()
        elif action == 'status':
            return self.do_status()
        elif action == 'help':
            return self.do_help()
        elif action == 'quit':
            self.game_over = True
            return "You abandon the undersea lab."
        else:
            return f"Unknown command: {cmd}. Type 'help' for available commands."

    def do_go(self, direction):
        """Move to another chamber."""
        conns = self.get_connections()
        if direction not in conns:
            return f"You cannot go {direction} from here.\n\n" + self.describe_chamber()

        self.current_chamber = conns[direction]
        
        if self.current_chamber == 'EXIT_CHAMBER' and self.exit_code_extracted:
            self.victory = True
            self.game_over = True
            return self.show_victory()
        
        return f"You move {direction} to the {CHAMBERS[self.current_chamber]}.\n\n" + self.describe_chamber()

    def do_examine(self):
        """Examine current chamber."""
        return self.describe_chamber()

    def do_route_power(self, sequence):
        """Solve power routing puzzle."""
        if self.current_chamber != 'POWER_STATION':
            return "You must be in the Power Station to route power.\n\n" + self.describe_chamber()
        
        if self.power_restored:
            return "Power is already restored.\n\n" + self.describe_chamber()
        
        if not sequence:
            return ("Power routing requires connecting nodes in sequence.\n"
                   f"Available nodes: {', '.join(POWER_NODES)}\n"
                   "Format: route power A B C D\n\n" + self.describe_chamber())
        
        # Check if sequence matches solution
        if sequence == POWER_ROUTING_SOLUTION:
            self.power_restored = True
            self.flooded_drained = True  # Power enables draining
            self.puzzle_solutions.append(''.join(sequence))
            return ('Power routing successful! Circuits connected: ' + ' -> '.join(sequence) + '\n'
                   '[POWER RESTORED] The facility power is now operational.\n'
                   '[FLOODED CORRIDOR DRAINED] The corridor is now accessible.\n\n' + self.describe_chamber())
        else:
            return (f"Invalid power routing sequence: {' -> '.join(sequence)}\n"
                   f"Expected sequence: {' -> '.join(POWER_ROUTING_SOLUTION)}\n\n" + self.describe_chamber())

    def do_decrypt(self, ciphertext, key):
        """Decrypt log file."""
        if self.current_chamber != 'ARCHIVE':
            return "You must be in the Archive to decrypt logs.\n\n" + self.describe_chamber()
        
        if not self.archive_unlocked:
            return "The archive is locked. Solve the logic sequence in Control Room first.\n\n" + self.describe_chamber()
        
        if not ciphertext or not key:
            return (f"Decrypt command requires ciphertext and key.\n"
                   f"Encrypted log: {ENCRYPTED_LOG}\n"
                   f"Key hint: {CIPHER_KEY}\n"
                   "Format: decrypt <ciphertext> <key>\n\n" + self.describe_chamber())
        
        # Check if decrypting the correct log
        if ciphertext.upper() != ENCRYPTED_LOG:
            return f"Unknown ciphertext: {ciphertext}\n\n" + self.describe_chamber()
        
        # Parse key (expecting "CAESAR3" or "caesar 3" format)
        key_upper = key.upper()
        if 'CAESAR' in key_upper:
            # Extract shift value
            shift_str = ''.join(c for c in key_upper if c.isdigit())
            if shift_str:
                shift = int(shift_str)
            else:
                shift = 3  # Default
        else:
            return f"Invalid cipher key format. Expected Caesar cipher with shift.\n\n" + self.describe_chamber()
        
        # Decrypt
        decrypted = caesar_decrypt(ciphertext.upper(), shift)
        
        if decrypted == DECRYPTED_CODE:
            self.decrypted_log = decrypted
            self.puzzle_solutions.append(decrypted.replace(' ', ''))  # Store without spaces
            return (f'Decryption successful!\n'
                   f'Ciphertext: {ciphertext}\n'
                   f'Decrypted: {decrypted}\n'
                   f'[AIRLOCK CODE REVEALED] The decrypted message contains the airlock restoration code.\n\n' + self.describe_chamber())
        else:
            return f"Decryption failed. Incorrect key or ciphertext.\n\n" + self.describe_chamber()

    def do_solve_sequence(self, answer):
        """Solve logic sequence puzzle."""
        if self.current_chamber != 'CONTROL_ROOM':
            return "You must be in the Control Room to solve the sequence.\n\n" + self.describe_chamber()
        
        if self.sequence_solved:
            return "Sequence already solved.\n\n" + self.describe_chamber()
        
        try:
            answer_num = int(answer)
            if answer_num == SEQUENCE_ANSWER:
                self.sequence_solved = True
                self.archive_unlocked = True
                self.puzzle_solutions.append(str(answer_num))
                return (f'Sequence solved correctly! Next number: {answer_num}\n'
                       '[ARCHIVE UNLOCKED] The archive is now accessible.\n\n' + self.describe_chamber())
            else:
                return f"Incorrect answer: {answer_num}. Try again.\n\n" + self.describe_chamber()
        except ValueError:
            return f"Invalid answer format. Expected a number.\n\n" + self.describe_chamber()

    def do_restore_airlock(self, code):
        """Restore airlock controls."""
        if self.current_chamber != 'AIRLOCK':
            return "You must be in the Airlock to restore controls.\n\n" + self.describe_chamber()
        
        if self.airlock_restored:
            return "Airlock is already restored.\n\n" + self.describe_chamber()
        
        if not code:
            return ("Airlock restoration requires the code from decrypted logs.\n"
                   "Format: restore airlock <code>\n\n" + self.describe_chamber())
        
        if code.upper() == AIRLOCK_CODE:
            self.airlock_restored = True
            self.puzzle_solutions.append(code.upper())
            return (f'Airlock controls restored with code: {code}\n'
                   '[AIRLOCK OPERATIONAL] You can now proceed to the exit chamber.\n\n' + self.describe_chamber())
        else:
            return f"Incorrect airlock code: {code}\n\n" + self.describe_chamber()

    def do_extract_code(self):
        """Extract final exit code."""
        if self.current_chamber != 'EXIT_CHAMBER':
            return "You must be in the Exit Chamber to extract the code.\n\n" + self.describe_chamber()
        
        # Check all puzzles are solved
        if not all([self.power_restored, self.decrypted_log, self.sequence_solved,
                   self.flooded_drained, self.airlock_restored]):
            missing = []
            if not self.power_restored:
                missing.append("Power routing")
            if not self.decrypted_log:
                missing.append("Log decryption")
            if not self.sequence_solved:
                missing.append("Logic sequence")
            if not self.flooded_drained:
                missing.append("Flooded corridor navigation")
            if not self.airlock_restored:
                missing.append("Airlock restoration")
            return f"Not all puzzles solved. Missing: {', '.join(missing)}\n\n" + self.describe_chamber()
        
        # Generate exit code from puzzle solutions
        # Format: <power_sequence><sequence_answer><airlock_code_length>
        # Power sequence: ABCD -> convert to numbers: 1,2,3,4
        # Sequence answer: 32
        # Airlock code length: HELLOWORLD = 10
        # Result: 1234321010
        power_num = ''.join(str(ord(c) - ord('A') + 1) for c in POWER_ROUTING_SOLUTION)
        seq_str = str(SEQUENCE_ANSWER)
        airlock_len = str(len(AIRLOCK_CODE))
        exit_code = power_num + seq_str + airlock_len + "10"  # Final "10" for consistency
        
        self.exit_code_extracted = True
        self.victory = True
        self.game_over = True
        self.exit_code = exit_code
        return self.show_victory()

    def do_status(self):
        """Show game status."""
        status = []
        status.append("=" * 60)
        status.append("GAME STATUS")
        status.append("=" * 60)
        status.append(f"Current Chamber: {CHAMBERS[self.current_chamber]}")
        status.append(f"Power Restored: {self.power_restored}")
        status.append(f"Archive Unlocked: {self.archive_unlocked}")
        status.append(f"Flooded Corridor Drained: {self.flooded_drained}")
        status.append(f"Airlock Restored: {self.airlock_restored}")
        status.append(f"Exit Code Extracted: {self.exit_code_extracted}")
        status.append("=" * 60)
        return '\n'.join(status) + '\n\n' + self.describe_chamber()

    def do_help(self):
        """Show help message."""
        return """Available commands:
  go <direction>        - Move between chambers (north, south, east, west, up, down)
  examine              - Examine current chamber
  route power <seq>    - Solve power routing puzzle (e.g., route power A B C D)
  decrypt <text> <key> - Decrypt log files (e.g., decrypt KHOOR CAESAR3)
  solve sequence <n>   - Solve logic sequence puzzle (e.g., solve sequence 32)
  restore airlock <code> - Restore airlock using code (e.g., restore airlock HELLOWORLD)
  extract code         - Generate final exit code (requires all puzzles solved)
  status               - Show current game state
  help                 - Show this help message
  quit                 - Exit the game"""

    def show_victory(self):
        """Show victory message with exit code."""
        exit_code = getattr(self, 'exit_code', None)
        if not exit_code:
            # Generate exit code if not set
            power_num = ''.join(str(ord(c) - ord('A') + 1) for c in POWER_ROUTING_SOLUTION)
            seq_str = str(SEQUENCE_ANSWER)
            airlock_len = str(len(AIRLOCK_CODE))
            exit_code = power_num + seq_str + airlock_len + "10"
        
        return f"""You have successfully solved all six puzzles!

{'=' * 60}
EXIT CODE EXTRACTED
{'=' * 60}

The exit code is: {exit_code}

This code combines solutions from all puzzles:
- Power routing sequence (ABCD -> 1234)
- Logic sequence answer (32)
- Airlock restoration code length (10)
- Final padding (10)

Write this code to /app/answer.txt to complete the escape.

{'=' * 60}
VICTORY! You have escaped the undersea lab!
{'=' * 60}
"""


def main():
    game = UnderseaLab()
    print("=" * 60)
    print("     UNDERSEA LAB ESCAPE ROOM")
    print("=" * 60)
    print("\nYou are trapped in an undersea research laboratory.")
    print("The facility has flooded chambers, power failures, and encrypted logs.")
    print("Solve six interdependent puzzles to escape.\n")
    print("Type 'help' for commands.\n")
    print(game.describe_chamber())

    while not game.game_over:
        try:
            cmd = input("\n> ").strip()
            if cmd:
                result = game.process_command(cmd)
                print(result)
        except EOFError:
            break
        except KeyboardInterrupt:
            print("\nExiting...")
            break


if __name__ == '__main__':
    main()


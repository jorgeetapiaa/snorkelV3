#!/usr/bin/env python3
"""Time Loop Mansion - A text adventure puzzle game."""

import base64
import hashlib
import os
import random
from datetime import date

# Obfuscated vault phrase components - requires decoding and combination
_PHRASE_PARTS = [
    b'Q0hST05PUw==',  # Component 1
    b'RVRFUk5BTA==',  # Component 2
    b'TUlETklHSFQ=',  # Component 3
    b'QVdBSVRT',      # Component 4
]

# Integrity verification hash (first 16 chars of SHA256)
_PHRASE_VERIFICATION = "a8c9b7e2d1f34a56"


def _compute_vault_phrase():
    """Compute the vault phrase at runtime - never stored in plaintext."""
    parts = [base64.b64decode(p).decode('utf-8') for p in _PHRASE_PARTS]
    phrase = " ".join(parts)
    return phrase


# Vigenere cipher for the puzzle
CIPHER_KEY = "TIMELOOP"

# Pre-computed encoded phrase (Vigenere encoded with key TIMELOOP)
ENCODED_VAULT_PHRASE = "VPDSYCG TMMDRLZ AXWVUKSH OLTQFW"


def vigenere_encode(plaintext, key):
    """Encode text using Vigenere cipher."""
    result = []
    key_len = len(key)
    key_int = [ord(k.upper()) - ord('A') for k in key]
    i = 0
    for char in plaintext:
        if char.isalpha():
            shift = key_int[i % key_len]
            if char.isupper():
                result.append(chr((ord(char) - ord('A') + shift) % 26 + ord('A')))
            else:
                result.append(chr((ord(char) - ord('a') + shift) % 26 + ord('a')))
            i += 1
        else:
            result.append(char)
    return ''.join(result)


def vigenere_decode(ciphertext, key):
    """Decode text using Vigenere cipher."""
    result = []
    key_len = len(key)
    key_int = [ord(k.upper()) - ord('A') for k in key]
    i = 0
    for char in ciphertext:
        if char.isalpha():
            shift = key_int[i % key_len]
            if char.isupper():
                result.append(chr((ord(char) - ord('A') - shift) % 26 + ord('A')))
            else:
                result.append(chr((ord(char) - ord('a') - shift) % 26 + ord('a')))
            i += 1
        else:
            result.append(char)
    return ''.join(result)


def get_session_seed():
    """Generate a reproducible seed discoverable in-game."""
    # Allow override for Oracle testing
    if 'MANSION_SEED' in os.environ:
        return int(os.environ['MANSION_SEED'])

    # Default: day-based seed (reproducible within same day)
    seed_source = date.today().isoformat()
    return int(hashlib.sha256(seed_source.encode()).hexdigest()[:8], 16)


def generate_npc_config(seed):
    """Generate NPC patterns and intervals from seed."""
    rng = random.Random(seed)

    available_rooms = ['LIBRARY', 'BALLROOM', 'KITCHEN', 'GARDEN',
                       'TOWER', 'CELLAR', 'STUDY', 'GALLERY',
                       'CHAPEL', 'ATTIC']

    config = {}

    # Lady Chronos: 4-6 rooms, interval 4-6
    chronos_rooms = rng.sample(available_rooms, rng.randint(4, 6))
    config['chronos'] = {
        'pattern': chronos_rooms,
        'interval': rng.randint(4, 6),
    }

    # Professor Pendulum: 4-6 rooms, interval 3-5
    pendulum_rooms = rng.sample(available_rooms, rng.randint(4, 6))
    config['pendulum'] = {
        'pattern': pendulum_rooms,
        'interval': rng.randint(3, 5),
    }

    # Clockwork Child: 5-7 rooms, interval 2-4
    child_rooms = rng.sample(available_rooms, rng.randint(5, 7))
    config['child'] = {
        'pattern': child_rooms,
        'interval': rng.randint(2, 4),
    }

    return config


ROOMS = {
    'FOYER': 'Grand Foyer',
    'LIBRARY': 'Dusty Library',
    'BALLROOM': 'Echoing Ballroom',
    'KITCHEN': 'Abandoned Kitchen',
    'GARDEN': 'Overgrown Garden',
    'TOWER': 'Clock Tower',
    'CELLAR': 'Wine Cellar',
    'STUDY': 'Master Study',
    'GALLERY': 'Portrait Gallery',
    'CHAPEL': 'Forgotten Chapel',
    'VAULT': 'The Vault',
    'ATTIC': 'Creaking Attic',
}

ROOM_DESCRIPTIONS = {
    'FOYER': 'An ornate chandelier hangs overhead, dust motes swirling in dim light.',
    'LIBRARY': 'Ancient tomes line the walls, their spines cracked with age.',
    'BALLROOM': 'Mirror walls reflect endless versions of yourself across a dusty dance floor.',
    'KITCHEN': 'Cold ovens and rusty pans. Something once cooked here, long ago.',
    'GARDEN': 'Twisted vines crawl over stone paths. The sky above never changes.',
    'TOWER': 'A massive pendulum swings eternally. The clock face reads all times at once.',
    'CELLAR': 'Dusty wine bottles line the walls. The air is cold and still.',
    'STUDY': 'A grandfather clock ticks in the corner. Papers are scattered on a locked desk.',
    'GALLERY': 'Portraits line the walls. Their eyes seem to follow your every move.',
    'CHAPEL': 'Broken pews face a shattered stained glass window. Light filters through.',
    'VAULT': 'Temporal energy swirls around you. Ancient runes glow on a central pedestal.',
    'ATTIC': 'Cobwebs drape everything. Old trunks contain forgotten memories.',
}

# Phase A: turns 1-10, 41-50, 81-90...
CONNECTIONS_A = {
    'FOYER': {'north': 'KITCHEN'},
    'KITCHEN': {'north': 'BALLROOM', 'south': 'FOYER', 'east': 'GARDEN', 'west': 'CELLAR'},
    'GARDEN': {'west': 'KITCHEN', 'north': 'LIBRARY'},
    'CELLAR': {'east': 'KITCHEN', 'north': 'STUDY'},
    'BALLROOM': {'north': 'GALLERY', 'south': 'KITCHEN', 'east': 'LIBRARY', 'west': 'STUDY'},
    'LIBRARY': {'west': 'BALLROOM', 'south': 'GARDEN', 'north': 'CHAPEL'},
    'STUDY': {'east': 'BALLROOM', 'south': 'CELLAR', 'north': 'TOWER'},
    'GALLERY': {'south': 'BALLROOM', 'east': 'CHAPEL', 'west': 'TOWER', 'up': 'ATTIC'},
    'CHAPEL': {'west': 'GALLERY', 'south': 'LIBRARY'},
    'TOWER': {'east': 'GALLERY', 'south': 'STUDY'},
    'ATTIC': {'down': 'GALLERY'},
    'VAULT': {'north': 'FOYER'},
}

# Phase B: turns 11-20, 51-60, 91-100...
CONNECTIONS_B = {
    'FOYER': {'north': 'KITCHEN', 'east': 'GARDEN'},
    'KITCHEN': {'north': 'BALLROOM', 'south': 'FOYER', 'west': 'STUDY'},
    'GARDEN': {'west': 'FOYER', 'north': 'CHAPEL'},
    'CELLAR': {'north': 'STUDY'},
    'BALLROOM': {'north': 'GALLERY', 'south': 'KITCHEN', 'east': 'LIBRARY', 'west': 'TOWER'},
    'LIBRARY': {'west': 'BALLROOM', 'south': 'FOYER', 'east': 'GARDEN'},
    'STUDY': {'east': 'KITCHEN', 'south': 'CELLAR'},
    'GALLERY': {'south': 'BALLROOM', 'east': 'CHAPEL', 'up': 'ATTIC'},
    'CHAPEL': {'west': 'GALLERY', 'south': 'GARDEN'},
    'TOWER': {'east': 'BALLROOM'},
    'ATTIC': {'down': 'GALLERY'},
    'VAULT': {'north': 'FOYER'},
}

# Phase C: turns 21-30, 61-70...
CONNECTIONS_C = {
    'FOYER': {'north': 'KITCHEN', 'west': 'LIBRARY', 'east': 'CELLAR'},
    'KITCHEN': {'north': 'BALLROOM', 'south': 'FOYER', 'west': 'STUDY'},
    'GARDEN': {'north': 'CELLAR', 'east': 'CHAPEL'},
    'CELLAR': {'west': 'FOYER', 'south': 'GARDEN'},
    'BALLROOM': {'north': 'TOWER', 'south': 'LIBRARY', 'east': 'KITCHEN', 'west': 'GALLERY'},
    'LIBRARY': {'south': 'CHAPEL', 'east': 'FOYER', 'north': 'BALLROOM'},
    'STUDY': {'west': 'TOWER', 'south': 'KITCHEN'},
    'GALLERY': {'east': 'BALLROOM', 'south': 'CHAPEL'},
    'CHAPEL': {'west': 'GARDEN', 'north': 'LIBRARY'},
    'TOWER': {'west': 'ATTIC', 'south': 'BALLROOM', 'east': 'STUDY'},
    'ATTIC': {'down': 'GALLERY', 'east': 'TOWER'},
    'VAULT': {'north': 'FOYER'},
}

# Phase D: turns 31-40, 71-80...
CONNECTIONS_D = {
    'FOYER': {'north': 'BALLROOM', 'west': 'CELLAR', 'up': 'TOWER'},
    'KITCHEN': {'south': 'GARDEN', 'north': 'BALLROOM', 'west': 'CELLAR', 'east': 'LIBRARY'},
    'GARDEN': {'north': 'KITCHEN'},
    'CELLAR': {'east': 'FOYER', 'north': 'KITCHEN'},
    'BALLROOM': {'north': 'STUDY', 'south': 'KITCHEN', 'east': 'CHAPEL', 'west': 'FOYER'},
    'LIBRARY': {'west': 'KITCHEN', 'north': 'CHAPEL'},
    'STUDY': {'east': 'GALLERY', 'south': 'BALLROOM', 'north': 'TOWER'},
    'GALLERY': {'south': 'CHAPEL', 'west': 'STUDY'},
    'CHAPEL': {'south': 'LIBRARY', 'west': 'BALLROOM', 'north': 'GALLERY'},
    'TOWER': {'down': 'FOYER', 'south': 'STUDY'},
    'ATTIC': {'down': 'TOWER'},
    'VAULT': {'north': 'FOYER'},
}

PHASE_CONNECTIONS = [CONNECTIONS_A, CONNECTIONS_B, CONNECTIONS_C, CONNECTIONS_D]

# NPC definitions now generated dynamically from seed - see generate_npc_config()


class TimeLoopMansion:
    def __init__(self):
        self.seed = get_session_seed()
        self.npc_config = generate_npc_config(self.seed)
        self.turn = 1
        self.current_room = 'FOYER'
        self.keys = set()
        self.cipher_clues = []  # Collected cipher fragments
        self.vault_unlocked = False
        self.game_over = False
        self.victory = False

    def get_phase(self):
        cycle_position = (self.turn - 1) % 40
        return cycle_position // 10

    def get_phase_name(self):
        return ['A', 'B', 'C', 'D'][self.get_phase()]

    def get_connections(self):
        if self.current_room == 'VAULT':
            return {'north': 'FOYER'}
        conns = PHASE_CONNECTIONS[self.get_phase()].get(self.current_room, {}).copy()
        if self.current_room == 'FOYER' and self.vault_unlocked:
            conns['south'] = 'VAULT'
        return conns

    def get_npc_location(self, npc_name):
        """Get NPC location based on seed-derived config."""
        cfg = self.npc_config[npc_name]
        cycle_position = (self.turn - 1) // cfg['interval']
        return cfg['pattern'][cycle_position % len(cfg['pattern'])]

    def get_chronos_location(self):
        return self.get_npc_location('chronos')

    def get_pendulum_location(self):
        return self.get_npc_location('pendulum')

    def get_child_location(self):
        return self.get_npc_location('child')

    def get_npcs_in_room(self):
        npcs = []
        if self.get_chronos_location() == self.current_room and 'silver' not in self.keys:
            npcs.append('chronos')
        if self.get_pendulum_location() == self.current_room and 'bronze' not in self.keys:
            npcs.append('pendulum')
        if self.get_child_location() == self.current_room and 'golden' not in self.keys:
            npcs.append('child')
        return npcs

    def describe_room(self):
        lines = []
        lines.append('=' * 50)
        lines.append(f"Turn {self.turn} | Phase {self.get_phase_name()} | {ROOMS[self.current_room]}")
        lines.append('=' * 50)
        lines.append(f"You are in the {ROOMS[self.current_room]}.")
        lines.append(ROOM_DESCRIPTIONS[self.current_room])

        # TOWER reveals the temporal seed for computing NPC patterns
        if self.current_room == 'TOWER':
            lines.append(f"\nThe clock face displays temporal coordinates: {self.seed:08X}")
            lines.append("These coordinates determine how time flows in this mansion...")

        npcs = self.get_npcs_in_room()
        if 'chronos' in npcs:
            lines.append("Lady Chronos stands by the window, gazing at the stars.")
        if 'pendulum' in npcs:
            lines.append("Professor Pendulum examines an ancient mechanism intently.")
        if 'child' in npcs:
            lines.append("The Clockwork Child giggles softly in the corner.")

        conns = self.get_connections()
        exits = ', '.join([f"{d} ({ROOMS[r]})" for d, r in sorted(conns.items())])
        lines.append(f"\nExits: {exits}")
        lines.append('-' * 50)
        return '\n'.join(lines)

    def advance_turn(self):
        self.turn += 1

    def process_command(self, cmd):
        cmd = cmd.strip().lower()
        if not cmd:
            return "Please enter a command."

        parts = cmd.split()
        action = parts[0]

        if action == 'go' and len(parts) > 1:
            direction = parts[1]
            return self.do_go(direction)
        elif action == 'look':
            return self.describe_room()
        elif action == 'talk':
            return self.do_talk()
        elif action == 'wait':
            return self.do_wait()
        elif action == 'unlock' and len(parts) > 1 and parts[1] == 'vault':
            return self.do_unlock()
        elif action == 'inventory':
            return self.do_inventory()
        elif action == 'help':
            return self.do_help()
        elif action == 'quit':
            self.game_over = True
            return "You abandon the mansion to its eternal loop."
        else:
            return f"Unknown command: {cmd}. Type 'help' for available commands."

    def do_go(self, direction):
        conns = self.get_connections()
        if direction not in conns:
            return "You cannot go that way."

        self.current_room = conns[direction]
        self.advance_turn()

        if self.current_room == 'VAULT':
            self.victory = True
            self.game_over = True
            return self.show_victory()

        return f"You walk {direction} to the {ROOMS[self.current_room]}.\n\n" + self.describe_room()

    def do_talk(self):
        npcs = self.get_npcs_in_room()
        if not npcs:
            self.advance_turn()
            return "There is no one here to talk to.\n\n" + self.describe_room()

        npc = npcs[0]

        if npc == 'chronos':
            self.keys.add('silver')
            self.cipher_clues.append('TIME')
            self.advance_turn()
            return ('Lady Chronos turns to you with knowing eyes.\n'
                    '"Ah, you\'ve found me at the right moment. Take this."\n'
                    'She hands you the SILVER KEY.\n\n'
                    '"Remember: The first half of the cipher is TIME..."\n\n'
                    '[Cipher fragment: TIME]\n'
                    '[You received the Silver Key!]\n\n' + self.describe_room())
        elif npc == 'pendulum':
            self.keys.add('bronze')
            self.cipher_clues.append('LOOP')
            self.advance_turn()
            return ('Professor Pendulum looks up from his work.\n'
                    '"The gears align... yes, this is the time. Here."\n'
                    'He hands you the BRONZE KEY.\n\n'
                    '"The second half completes the cycle: LOOP"\n\n'
                    '[Cipher fragment: LOOP]\n'
                    '[You received the Bronze Key!]\n\n' + self.describe_room())
        elif npc == 'child':
            self.keys.add('golden')
            self.advance_turn()
            return ('The Clockwork Child skips toward you.\n'
                    '"Hehe! You found me! Here\'s your prize!"\n'
                    'They hand you the GOLDEN KEY.\n\n'
                    '"Put them together! TIMELOOP unlocks the runes!"\n\n'
                    '[You received the Golden Key!]\n\n' + self.describe_room())

        return "Error in talk command"

    def do_wait(self):
        self.advance_turn()
        return "Time passes. The grandfather clock ticks forward.\n\n" + self.describe_room()

    def do_unlock(self):
        if self.current_room != 'FOYER':
            return "You can only unlock the vault from the Grand Foyer."
        if len(self.keys) < 3:
            missing = []
            if 'silver' not in self.keys:
                missing.append('Silver')
            if 'bronze' not in self.keys:
                missing.append('Bronze')
            if 'golden' not in self.keys:
                missing.append('Golden')
            return f"You need all 3 keys. Missing: {', '.join(missing)} Key(s)."

        self.vault_unlocked = True
        self.advance_turn()
        return ('You insert the Silver, Bronze, and Golden keys into the vault door.\n'
                'The mechanisms whir and click. The door swings open!\n'
                'You may now go south to enter the VAULT.\n\n' + self.describe_room())

    def do_inventory(self):
        if not self.keys:
            return "You are not carrying anything."
        items = []
        if 'silver' in self.keys:
            items.append('- Silver Key')
        if 'bronze' in self.keys:
            items.append('- Bronze Key')
        if 'golden' in self.keys:
            items.append('- Golden Key')
        return "You are carrying:\n" + '\n'.join(items)

    def do_help(self):
        return """Available commands:
  go <direction> - Move in a direction (north, south, east, west, up, down)
  look          - Examine your surroundings
  talk          - Speak with someone in the room
  wait          - Let time pass (advances turn)
  unlock vault  - Attempt to unlock the vault (requires 3 keys, at FOYER)
  inventory     - Check what you're carrying
  help          - Show this help message
  quit          - Exit the game"""

    def show_victory(self):
        collected_key = ''.join(self.cipher_clues) if self.cipher_clues else '???'

        return f"""You step into the VAULT.

Temporal energy swirls around you. On a pedestal at the center,
ancient runes glow with otherworldly light, spelling out:

  "{ENCODED_VAULT_PHRASE}"

The cipher fragments you collected form: {collected_key}

To discover the true secret phrase, you must decode these runes
using the Vigenere cipher with your collected key.

{'=' * 50}
You have reached the VAULT!
Total turns: {self.turn}
{'=' * 50}

HINT: Apply Vigenere decryption with key "{collected_key}" to the encoded runes above."""


def main():
    game = TimeLoopMansion()
    print("=" * 50)
    print("     TIME LOOP MANSION")
    print("=" * 50)
    print("\nYou awaken in a grand foyer. The air shimmers strangely.")
    print("Three ghostly figures roam this mansion, each carrying a key.")
    print("Find them at the right moments to unlock the vault's secret.\n")
    print("Type 'help' for commands.\n")
    print(game.describe_room())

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

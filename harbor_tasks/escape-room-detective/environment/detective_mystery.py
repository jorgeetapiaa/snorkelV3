#!/usr/bin/env python3
"""Detective Mystery - A text-based detective game."""

# Rooms and their descriptions
ROOMS = {
    'LOBBY': 'Grand Lobby',
    'STUDY': 'Study Room',
    'KITCHEN': 'Kitchen',
    'BEDROOM': 'Bedroom',
}

ROOM_DESCRIPTIONS = {
    'LOBBY': 'A grand entrance hall with marble floors. Portraits line the walls.',
    'STUDY': 'A room filled with bookshelves and a large desk. Papers are scattered about.',
    'KITCHEN': 'A spacious kitchen. Something feels off here...',
    'BEDROOM': 'An elegantly furnished bedroom. Personal items are visible.',
}

# Room connections (bidirectional)
ROOM_CONNECTIONS = {
    'LOBBY': ['STUDY', 'KITCHEN', 'BEDROOM'],
    'STUDY': ['LOBBY'],
    'KITCHEN': ['LOBBY'],
    'BEDROOM': ['LOBBY'],
}

# Suspects and their locations
SUSPECTS = {
    'butler': {
        'location': 'KITCHEN',
        'name': 'Butler',
        'questioned': False,
    },
    'maid': {
        'location': 'BEDROOM',
        'name': 'Maid',
        'questioned': False,
    },
}

# Items and their locations
ITEMS = {
    'fingerprints': {
        'location': 'KITCHEN',
        'name': 'Fingerprints',
        'collected': False,
        'clue': "Butler's fingerprints found on the knife",
    },
    'note': {
        'location': 'STUDY',
        'name': 'Threat Letter',
        'collected': False,
        'clue': 'Threat letter mentioning inheritance dispute',
    },
    'time_log': {
        'location': 'KITCHEN',
        'name': 'Time Log',
        'collected': False,
        'clue': "Time log shows Butler was in kitchen at 8pm",
    },
    'witness_statement': {
        'location': None,  # Obtained from questioning
        'name': 'Witness Statement',
        'collected': False,
        'clue': "Maid saw Butler arguing with victim before the crime",
    },
    'motive_evidence': {
        'location': None,  # Obtained from questioning
        'name': 'Motive Evidence',
        'collected': False,
        'clue': "Butler admits to severe financial troubles and gambling debts",
    },
}


class DetectiveMystery:
    def __init__(self):
        self.current_room = 'LOBBY'
        self.clues_collected = []
        self.suspects_questioned = set()
        self.items_collected = set()
        self.game_over = False
        self.victory = False

    def get_suspects_in_room(self):
        """Get suspects present in current room."""
        suspects = []
        for suspect_id, suspect_data in SUSPECTS.items():
            if suspect_data['location'] == self.current_room:
                suspects.append(suspect_id)
        return suspects

    def get_items_in_room(self):
        """Get items available in current room."""
        items = []
        for item_id, item_data in ITEMS.items():
            if item_data['location'] == self.current_room and not item_data['collected']:
                items.append(item_id)
        return items

    def describe_room(self):
        """Generate room description."""
        lines = []
        lines.append('=' * 50)
        lines.append(f"You are in the {ROOMS[self.current_room]}.")
        lines.append(ROOM_DESCRIPTIONS[self.current_room])
        lines.append('')

        # Show suspects
        suspects = self.get_suspects_in_room()
        if suspects:
            suspect_names = [SUSPECTS[s]['name'] for s in suspects]
            lines.append(f"Suspects here: {', '.join(suspect_names)}")
        else:
            lines.append("No suspects in this room.")

        # Show items
        items = self.get_items_in_room()
        if items:
            item_names = [ITEMS[i]['name'] for i in items]
            lines.append(f"Items here: {', '.join(item_names)}")
        else:
            lines.append("No collectible items in this room.")

        # Show exits
        exits = ROOM_CONNECTIONS.get(self.current_room, [])
        if exits:
            exit_names = [ROOMS[r] for r in exits]
            lines.append(f"Exits: {', '.join(exit_names)}")
        lines.append('-' * 50)
        return '\n'.join(lines)

    def process_command(self, cmd):
        """Process a game command."""
        cmd = cmd.strip().lower()
        if not cmd:
            return "Please enter a command."

        parts = cmd.split()
        action = parts[0]

        if action == 'move' and len(parts) > 1:
            room_name = parts[1].upper()
            return self.do_move(room_name)
        elif action == 'look':
            return self.describe_room()
        elif action == 'question' and len(parts) > 1:
            suspect_name = parts[1]
            return self.do_question(suspect_name)
        elif action == 'collect' and len(parts) > 1:
            item_name = '_'.join(parts[1:])
            return self.do_collect(item_name)
        elif action == 'inventory':
            return self.do_inventory()
        elif action == 'help':
            return self.do_help()
        elif action == 'quit':
            self.game_over = True
            return "You end your investigation."
        else:
            return f"Unknown command: {cmd}. Type 'help' for available commands."

    def do_move(self, room_name):
        """Move to another room."""
        # Find room by partial match
        matching_rooms = [r for r in ROOMS.keys() if r.startswith(room_name)]
        if not matching_rooms:
            return f"Room '{room_name}' not found. Available rooms: {', '.join(ROOMS.keys())}"

        target_room = matching_rooms[0]
        if target_room not in ROOM_CONNECTIONS.get(self.current_room, []):
            available = [ROOMS[r] for r in ROOM_CONNECTIONS.get(self.current_room, [])]
            return f"You cannot move to {ROOMS[target_room]} from here. Available exits: {', '.join(available)}"

        self.current_room = target_room
        return f"You move to the {ROOMS[self.current_room]}.\n\n" + self.describe_room()

    def do_question(self, suspect_name):
        """Question a suspect."""
        suspects = self.get_suspects_in_room()
        if not suspects:
            return "There are no suspects in this room to question."

        # Find suspect by partial match
        matching_suspects = [s for s in suspects if s.startswith(suspect_name.lower())]
        if not matching_suspects:
            suspect_names = [SUSPECTS[s]['name'] for s in suspects]
            return f"Suspect '{suspect_name}' not found here. Available: {', '.join(suspect_names)}"

        suspect_id = matching_suspects[0]
        suspect_data = SUSPECTS[suspect_id]

        if suspect_id in self.suspects_questioned:
            return f"You have already questioned {suspect_data['name']}. They have nothing more to add."

        self.suspects_questioned.add(suspect_id)

        # Give clues based on suspect
        if suspect_id == 'butler':
            clue1 = "Butler admits to severe financial troubles and gambling debts"
            clue2 = "Butler claims he was in the kitchen preparing dinner, but seems nervous"
            self.clues_collected.append(clue1)
            self.clues_collected.append(clue2)
            # Add motive_evidence clue
            if 'motive_evidence' in ITEMS and not ITEMS['motive_evidence']['collected']:
                ITEMS['motive_evidence']['collected'] = True
                self.items_collected.add('motive_evidence')
            return (
                f"You question {suspect_data['name']}.\n\n"
                f"{suspect_data['name']}: 'I... I have been having financial troubles. "
                f"Gambling debts, you see. But I had nothing to do with this! "
                f"I was just preparing dinner in the kitchen.'\n\n"
                f"[Clue collected: {clue1}]\n"
                f"[Clue collected: {clue2}]\n\n"
                + self.describe_room()
            )
        elif suspect_id == 'maid':
            clue1 = "Maid saw Butler arguing with victim before the crime"
            clue2 = "Maid confirms Butler was in the kitchen around 8pm"
            self.clues_collected.append(clue1)
            self.clues_collected.append(clue2)
            # Add witness_statement clue
            if 'witness_statement' in ITEMS and not ITEMS['witness_statement']['collected']:
                ITEMS['witness_statement']['collected'] = True
                self.items_collected.add('witness_statement')
            return (
                f"You question {suspect_data['name']}.\n\n"
                f"{suspect_data['name']}: 'I saw the Butler arguing with the victim earlier today. "
                f"They were talking about money and inheritance. "
                f"I also noticed the Butler was in the kitchen around 8pm, which is when... "
                f"well, you know.'\n\n"
                f"[Clue collected: {clue1}]\n"
                f"[Clue collected: {clue2}]\n\n"
                + self.describe_room()
            )

        return "Error in question command"

    def do_collect(self, item_name):
        """Collect an item."""
        items = self.get_items_in_room()
        if not items:
            return "There are no collectible items in this room."

        # Find item by partial match
        matching_items = [i for i in items if i.startswith(item_name.lower())]
        if not matching_items:
            item_names = [ITEMS[i]['name'] for i in items]
            return f"Item '{item_name}' not found here. Available: {', '.join(item_names)}"

        item_id = matching_items[0]
        item_data = ITEMS[item_id]

        if item_data['collected']:
            return f"You have already collected {item_data['name']}."

        item_data['collected'] = True
        self.items_collected.add(item_id)
        self.clues_collected.append(item_data['clue'])

        return (
            f"You collect {item_data['name']}.\n"
            f"[Clue collected: {item_data['clue']}]\n\n"
            + self.describe_room()
        )

    def do_inventory(self):
        """Show inventory."""
        if not self.clues_collected:
            return "You have not collected any clues yet."

        lines = []
        lines.append("=" * 50)
        lines.append("YOUR INVESTIGATION")
        lines.append("=" * 50)
        lines.append(f"\nClues collected: {len(self.clues_collected)}")
        lines.append("\nClues:")
        for i, clue in enumerate(self.clues_collected, 1):
            lines.append(f"  {i}. {clue}")
        lines.append("\nSuspects questioned:")
        if self.suspects_questioned:
            for suspect_id in self.suspects_questioned:
                lines.append(f"  - {SUSPECTS[suspect_id]['name']}")
        else:
            lines.append("  (none)")
        lines.append("\nItems collected:")
        if self.items_collected:
            for item_id in self.items_collected:
                lines.append(f"  - {ITEMS[item_id]['name']}")
        else:
            lines.append("  (none)")
        lines.append("=" * 50)
        return '\n'.join(lines)

    def do_help(self):
        """Show help message."""
        return """Available commands:
  move <room>      - Move to a connected room (e.g., move study, move kitchen)
  look             - Examine your current room
  question <name>  - Question a suspect in the current room (e.g., question butler)
  collect <item>   - Collect an item from the current room (e.g., collect fingerprints)
  inventory        - View your collected clues and items
  help             - Show this help message
  quit             - End the investigation"""


def main():
    game = DetectiveMystery()
    print("=" * 50)
    print("     DETECTIVE MYSTERY: THE MANSION CASE")
    print("=" * 50)
    print("\nA crime has been committed in this mansion.")
    print("Your task: Question suspects, collect evidence, and solve the case.")
    print("You must gather at least 5 clues before making your accusation.\n")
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


#!/bin/bash
set -e

cat > /app/charsheet.py << 'EOF'
"""D&D 5e Character Sheet Validator."""


class CharacterSheet:
    # Skill to ability mapping
    SKILL_ABILITIES = {
        'Athletics': 'strength',
        'Acrobatics': 'dexterity',
        'Sleight of Hand': 'dexterity',
        'Stealth': 'dexterity',
        'Arcana': 'intelligence',
        'History': 'intelligence',
        'Investigation': 'intelligence',
        'Nature': 'intelligence',
        'Religion': 'intelligence',
        'Animal Handling': 'wisdom',
        'Insight': 'wisdom',
        'Medicine': 'wisdom',
        'Perception': 'wisdom',
        'Survival': 'wisdom',
        'Deception': 'charisma',
        'Intimidation': 'charisma',
        'Performance': 'charisma',
        'Persuasion': 'charisma',
    }

    # Racial ability modifiers
    RACIAL_MODIFIERS = {
        'Human': {
            'strength': 1, 'dexterity': 1, 'constitution': 1,
            'intelligence': 1, 'wisdom': 1, 'charisma': 1
        },
        'Elf': {
            'strength': 0, 'dexterity': 2, 'constitution': 0,
            'intelligence': 0, 'wisdom': 0, 'charisma': 0
        },
        'Dwarf': {
            'strength': 0, 'dexterity': 0, 'constitution': 2,
            'intelligence': 0, 'wisdom': 0, 'charisma': 0
        },
        'Halfling': {
            'strength': 0, 'dexterity': 2, 'constitution': 0,
            'intelligence': 0, 'wisdom': 0, 'charisma': 0
        },
    }

    # Hit dice by class
    HIT_DICE = {
        'Fighter': 10,
        'Wizard': 6,
        'Cleric': 8,
        'Rogue': 8,
    }

    # Skill proficiencies by class
    SKILL_PROFICIENCY_COUNT = {
        'Fighter': 2,
        'Wizard': 2,
        'Cleric': 2,
        'Rogue': 4,
    }

    # Spell slots by class and level (simplified for Wizard only)
    SPELL_SLOTS = {
        'Wizard': {
            1: {1: 2},
            2: {1: 3},
            3: {1: 4, 2: 2},
            4: {1: 4, 2: 3},
            5: {1: 4, 2: 3, 3: 2},
        }
    }

    def __init__(self, name: str, char_class: str, race: str, level: int):
        """Initialize a D&D 5e character sheet."""
        self.name = name
        self.char_class = char_class
        self.race = race
        self.level = level

        # Base ability scores (before racial modifiers)
        self._base_abilities = {
            'strength': 10,
            'dexterity': 10,
            'constitution': 10,
            'intelligence': 10,
            'wisdom': 10,
            'charisma': 10,
        }

        # Character stats
        self._max_hp = 0
        self._skill_proficiencies = set()
        self._saving_throw_proficiencies = set()

    def set_ability_scores(self, strength: int, dexterity: int, constitution: int,
                          intelligence: int, wisdom: int, charisma: int) -> None:
        """Set base ability scores (before racial modifiers)."""
        scores = [strength, dexterity, constitution, intelligence, wisdom, charisma]

        # Validate range (8-15 for point buy)
        for score in scores:
            if score < 8 or score > 15:
                raise ValueError(f"Ability score {score} must be between 8 and 15")

        self._base_abilities = {
            'strength': strength,
            'dexterity': dexterity,
            'constitution': constitution,
            'intelligence': intelligence,
            'wisdom': wisdom,
            'charisma': charisma,
        }

    def get_ability_score(self, ability: str) -> int:
        """Get final ability score (with racial modifiers applied)."""
        base = self._base_abilities.get(ability, 10)
        racial_mod = self.RACIAL_MODIFIERS.get(self.race, {}).get(ability, 0)
        return base + racial_mod

    def get_ability_modifier(self, ability: str) -> int:
        """Get ability modifier for an ability score."""
        score = self.get_ability_score(ability)
        return (score - 10) // 2

    def get_proficiency_bonus(self) -> int:
        """Get proficiency bonus based on character level."""
        if self.level <= 4:
            return 2
        elif self.level <= 8:
            return 3
        elif self.level <= 12:
            return 4
        elif self.level <= 16:
            return 5
        else:
            return 6

    def set_max_hp(self, hp: int) -> None:
        """Set maximum hit points."""
        self._max_hp = hp

    def get_max_hp(self) -> int:
        """Get maximum hit points."""
        return self._max_hp

    def validate_hp(self) -> bool:
        """Validate that HP is reasonable for class/level/con."""
        hit_die = self.HIT_DICE.get(self.char_class, 8)
        con_mod = self.get_ability_modifier('constitution')

        if self.level == 1:
            # Level 1: max hit die + con mod
            expected_min = hit_die + con_mod
            expected_max = hit_die + con_mod
        else:
            # Higher levels: first level max + average for remaining
            avg_roll = (hit_die // 2) + 1
            expected_min = hit_die + con_mod + (self.level - 1) * (1 + con_mod)
            expected_max = hit_die + con_mod + (self.level - 1) * (hit_die + con_mod)

        # Allow some flexibility
        return expected_min <= self._max_hp <= expected_max

    def add_skill_proficiency(self, skill: str) -> None:
        """Add a skill proficiency."""
        max_skills = self.SKILL_PROFICIENCY_COUNT.get(self.char_class, 2)

        if len(self._skill_proficiencies) >= max_skills:
            raise ValueError(f"{self.char_class} can only have {max_skills} skill proficiencies")

        self._skill_proficiencies.add(skill)

    def get_skill_modifier(self, skill: str) -> int:
        """Get total skill modifier."""
        ability = self.SKILL_ABILITIES.get(skill, 'strength')
        modifier = self.get_ability_modifier(ability)

        if self.is_proficient_in_skill(skill):
            modifier += self.get_proficiency_bonus()

        return modifier

    def is_proficient_in_skill(self, skill: str) -> bool:
        """Check if character is proficient in a skill."""
        return skill in self._skill_proficiencies

    def get_armor_class(self, base_ac: int = 10) -> int:
        """Calculate armor class."""
        dex_mod = self.get_ability_modifier('dexterity')
        return base_ac + dex_mod

    def get_initiative(self) -> int:
        """Get initiative bonus."""
        return self.get_ability_modifier('dexterity')

    def get_spell_slots(self, spell_level: int) -> int:
        """Get number of spell slots for a given spell level."""
        if self.char_class not in self.SPELL_SLOTS:
            return 0

        class_slots = self.SPELL_SLOTS[self.char_class]
        level_slots = class_slots.get(self.level, {})
        return level_slots.get(spell_level, 0)

    def add_saving_throw_proficiency(self, ability: str) -> None:
        """Add proficiency in a saving throw."""
        self._saving_throw_proficiencies.add(ability)

    def get_saving_throw(self, ability: str) -> int:
        """Get saving throw modifier."""
        modifier = self.get_ability_modifier(ability)

        if ability in self._saving_throw_proficiencies:
            modifier += self.get_proficiency_bonus()

        return modifier

    def validate_point_buy(self) -> bool:
        """Validate that ability scores follow point buy rules."""
        point_costs = {
            8: 0,
            9: 1,
            10: 2,
            11: 3,
            12: 4,
            13: 5,
            14: 7,
            15: 9,
        }

        total_points = 0
        for ability, score in self._base_abilities.items():
            if score not in point_costs:
                return False
            total_points += point_costs[score]

        return total_points == 27

    def to_dict(self) -> dict:
        """Convert character to dictionary for JSON serialization."""
        return {
            'name': self.name,
            'char_class': self.char_class,
            'race': self.race,
            'level': self.level,
            'base_abilities': self._base_abilities.copy(),
            'max_hp': self._max_hp,
            'skill_proficiencies': list(self._skill_proficiencies),
            'saving_throw_proficiencies': list(self._saving_throw_proficiencies),
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'CharacterSheet':
        """Create character from dictionary."""
        char = cls(data['name'], data['char_class'], data['race'], data['level'])
        if data.get('base_abilities'):
            char._base_abilities = data['base_abilities'].copy()
        char._max_hp = data.get('max_hp', 0)
        char._skill_proficiencies = set(data.get('skill_proficiencies', []))
        char._saving_throw_proficiencies = set(data.get('saving_throw_proficiencies', []))
        return char


def load_characters(filepath: str) -> dict:
    """Load characters from JSON file."""
    import os
    if os.path.exists(filepath):
        with open(filepath) as f:
            return json.load(f)
    return {'characters': {}}


def save_characters(filepath: str, data: dict) -> None:
    """Save characters to JSON file."""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)


def main():
    """CLI entry point."""
    import sys
    import json as json_module

    if len(sys.argv) < 3:
        print("Usage: python3 charsheet.py <json_file> <command> [args...]")
        sys.exit(1)

    json_file = sys.argv[1]
    command = sys.argv[2]
    args = sys.argv[3:]

    data = load_characters(json_file)

    if command == "create":
        name, char_class, race, level = args[0], args[1], args[2], int(args[3])
        char = CharacterSheet(name, char_class, race, level)
        data['characters'][name] = char.to_dict()
        save_characters(json_file, data)
        print(json_module.dumps({"name": name, "class": char_class, "race": race, "level": level}))

    elif command == "set-abilities":
        name = args[0]
        scores = [int(x) for x in args[1:7]]
        char = CharacterSheet.from_dict(data['characters'][name])
        char.set_ability_scores(*scores)
        data['characters'][name] = char.to_dict()
        save_characters(json_file, data)

    elif command == "set-hp":
        name = args[0]
        hp = int(args[1])
        char = CharacterSheet.from_dict(data['characters'][name])
        char.set_max_hp(hp)
        data['characters'][name] = char.to_dict()
        save_characters(json_file, data)

    elif command == "add-skill":
        name = args[0]
        skill = args[1]
        char = CharacterSheet.from_dict(data['characters'][name])
        char.add_skill_proficiency(skill)
        data['characters'][name] = char.to_dict()
        save_characters(json_file, data)

    elif command == "info":
        name = args[0]
        char = CharacterSheet.from_dict(data['characters'][name])
        info = {
            "name": char.name,
            "class": char.char_class,
            "race": char.race,
            "level": char.level,
            "abilities": {
                "strength": char.get_ability_score("strength"),
                "dexterity": char.get_ability_score("dexterity"),
                "constitution": char.get_ability_score("constitution"),
                "intelligence": char.get_ability_score("intelligence"),
                "wisdom": char.get_ability_score("wisdom"),
                "charisma": char.get_ability_score("charisma"),
            },
            "hp": char.get_max_hp(),
            "ac": char.get_armor_class(),
            "initiative": char.get_initiative(),
            "proficiency_bonus": char.get_proficiency_bonus(),
        }
        print(json_module.dumps(info))

    elif command == "validate":
        name = args[0]
        char = CharacterSheet.from_dict(data['characters'][name])
        result = {
            "valid_point_buy": char.validate_point_buy(),
            "valid_hp": char.validate_hp(),
        }
        print(json_module.dumps(result))

    elif command == "list":
        names = sorted(data['characters'].keys())
        print(json_module.dumps(names))


if __name__ == "__main__":
    import json
    main()
EOF

echo "Character sheet validator created at /app/charsheet.py"

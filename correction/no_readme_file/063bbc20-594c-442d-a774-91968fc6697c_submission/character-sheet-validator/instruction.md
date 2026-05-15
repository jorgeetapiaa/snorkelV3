# D&D 5e Character Sheet Validator

Create a Python module that validates D&D 5e character sheets according to official rules, with both a Python API and a CLI tool that persists characters to JSON files.

## File Location

**You must create your solution at exactly this path: `/app/charsheet.py`**

The test suite imports from this exact location:
```python
from charsheet import CharacterSheet
```

## Task

Build a Python module at `/app/charsheet.py` that implements:
- Ability score validation (point buy system)
- Proficiency bonus calculation by level
- Hit point calculation with Constitution modifier
- Skill proficiency limits
- Spell slot validation by class and level
- Derived stat calculation (AC, initiative, etc.)
- Race and class modifiers
- **CLI tool with JSON file persistence**

## API

```python
class CharacterSheet:
    def __init__(self, name: str, char_class: str, race: str, level: int):
        """Initialize a D&D 5e character sheet.

        Args:
            name: Character name
            char_class: Class name (Fighter, Wizard, Cleric, Rogue, etc.)
            race: Race name (Human, Elf, Dwarf, Halfling, etc.)
            level: Character level (1-20)
        """
        pass

    def set_ability_scores(self, strength: int, dexterity: int, constitution: int,
                          intelligence: int, wisdom: int, charisma: int) -> None:
        """Set base ability scores (before racial modifiers).

        Args:
            strength, dexterity, constitution, intelligence, wisdom, charisma:
                Ability scores (must be in range 8-15 for point buy system)

        Raises:
            ValueError: If any score is outside the 8-15 range

        Note: This method only validates that scores are in the valid 8-15 range.
        Use validate_point_buy() separately to check if the total cost equals 27 points.
        """
        pass

    def get_ability_score(self, ability: str) -> int:
        """Get final ability score (with racial modifiers applied).

        Args:
            ability: One of 'strength', 'dexterity', 'constitution',
                    'intelligence', 'wisdom', 'charisma'

        Returns:
            Final ability score (after racial bonuses)
        """
        pass

    def get_ability_modifier(self, ability: str) -> int:
        """Get ability modifier for an ability score.

        Formula: (score - 10) // 2

        Args:
            ability: Ability name (e.g., 'strength')

        Returns:
            Ability modifier (e.g., +3 for score of 16)
        """
        pass

    def get_proficiency_bonus(self) -> int:
        """Get proficiency bonus based on character level.

        Returns:
            +2 at level 1-4, +3 at 5-8, +4 at 9-12, +5 at 13-16, +6 at 17-20
        """
        pass

    def set_max_hp(self, hp: int) -> None:
        """Set maximum hit points.

        Args:
            hp: Maximum hit points (must be positive)

        Note: This method stores the HP value. Use validate_hp() to check
        if the HP is reasonable for the character's class/level/constitution.
        """
        pass

    def get_max_hp(self) -> int:
        """Get maximum hit points."""
        pass

    def validate_hp(self) -> bool:
        """Validate that HP is reasonable for class/level/constitution.

        HP Range Calculation:
        - Minimum: (1 + con_mod) * level (rolling all 1s after level 1)
        - Maximum: (hit_die + con_mod) * level (max rolls every level)

        For a level 1 Wizard with +2 CON: min=3, max=8
        For a level 1 Fighter with +2 CON: min=3, max=12

        Returns:
            True if HP is within the valid min-max range for the character
        """
        pass

    def add_skill_proficiency(self, skill: str) -> None:
        """Add a skill proficiency.

        Args:
            skill: Skill name (e.g., 'Athletics', 'Stealth')

        Raises:
            ValueError: If too many proficiencies for the class
        """
        pass

    def get_skill_modifier(self, skill: str) -> int:
        """Get total skill modifier.

        Returns:
            Ability modifier + proficiency bonus (if proficient)
        """
        pass

    def is_proficient_in_skill(self, skill: str) -> bool:
        """Check if character is proficient in a skill.

        Args:
            skill: Skill name

        Returns:
            True if proficient
        """
        pass

    def get_armor_class(self, base_ac: int = 10) -> int:
        """Calculate armor class.

        Args:
            base_ac: Base AC (10 for unarmored, or armor value)

        Returns:
            AC = base_ac + dexterity modifier (for light/no armor)
        """
        pass

    def get_initiative(self) -> int:
        """Get initiative bonus.

        Returns:
            Dexterity modifier
        """
        pass

    def get_spell_slots(self, spell_level: int) -> int:
        """Get number of spell slots for a given spell level.

        Args:
            spell_level: Spell level (1-9)

        Returns:
            Number of slots (0 if class doesn't have spells or level too low)
        """
        pass

    def add_saving_throw_proficiency(self, ability: str) -> None:
        """Add proficiency in a saving throw.

        Args:
            ability: Ability name (e.g., 'strength')
        """
        pass

    def get_saving_throw(self, ability: str) -> int:
        """Get saving throw modifier.

        Args:
            ability: Ability name

        Returns:
            Ability modifier + proficiency bonus (if proficient)
        """
        pass

    def validate_point_buy(self) -> bool:
        """Validate that ability scores follow point buy rules.

        Point costs:
        - 8: 0 points
        - 9: 1 point
        - 10: 2 points
        - 11: 3 points
        - 12: 4 points
        - 13: 5 points
        - 14: 7 points
        - 15: 9 points

        Total: Must be exactly 27 points

        Returns:
            True if valid point buy
        """
        pass
```

## Rules Reference

### Ability Scores
- **Point Buy**: Characters get 27 points to distribute
- **Base Range**: 8-15 (before racial modifiers)
- **Point Costs**: See table above
- **Racial Modifiers**: Applied after point buy
  - Human: +1 to all abilities
  - Elf: +2 Dex
  - Dwarf: +2 Con
  - Halfling: +2 Dex

### Proficiency Bonus by Level
- Levels 1-4: +2
- Levels 5-8: +3
- Levels 9-12: +4
- Levels 13-16: +5
- Levels 17-20: +6

### Hit Points
- **Level 1**: Max hit die + Con modifier
- **Higher Levels**: Average of hit die + Con modifier per level
- **Hit Dice by Class**:
  - Fighter: d10 (avg 6)
  - Wizard: d6 (avg 4)
  - Cleric: d8 (avg 5)
  - Rogue: d8 (avg 5)

### Skills
- Each skill is tied to an ability score
- Characters get a fixed number of proficiencies based on class:
  - Fighter: 2 skills
  - Wizard: 2 skills
  - Cleric: 2 skills
  - Rogue: 4 skills
- Proficiency grants: +proficiency bonus to checks

### Skill-Ability Mapping
- **Strength**: Athletics
- **Dexterity**: Acrobatics, Sleight of Hand, Stealth
- **Intelligence**: Arcana, History, Investigation, Nature, Religion
- **Wisdom**: Animal Handling, Insight, Medicine, Perception, Survival
- **Charisma**: Deception, Intimidation, Performance, Persuasion

### Spell Slots (Wizard, Level 1-5)
- **Level 1**: 2 slots at 1st level
- **Level 2**: 3 slots at 1st level
- **Level 3**: 4 slots at 1st level, 2 at 2nd level
- **Level 4**: 4 slots at 1st level, 3 at 2nd level
- **Level 5**: 4 slots at 1st, 3 at 2nd, 2 at 3rd level

### Armor Class
- **Unarmored**: 10 + Dex modifier
- **Light Armor**: Base AC + Dex modifier
- **Medium Armor**: Base AC + Dex modifier (max +2)
- **Heavy Armor**: Base AC (no Dex modifier)

### Initiative
- Equal to Dexterity modifier

## Examples

```python
# Create a level 1 Human Fighter
char = CharacterSheet("Aragorn", "Fighter", "Human", 1)

# Set ability scores (before racial modifiers)
char.set_ability_scores(
    strength=15,      # +1 racial = 16 (+3)
    dexterity=14,     # +1 racial = 15 (+2)
    constitution=13,  # +1 racial = 14 (+2)
    intelligence=10,  # +1 racial = 11 (+0)
    wisdom=12,        # +1 racial = 13 (+1)
    charisma=8        # +1 racial = 9 (-1)
)

# Validate point buy
assert char.validate_point_buy()  # Should be True

# Check proficiency bonus
assert char.get_proficiency_bonus() == 2

# Set HP (Fighter d10 + Con mod = 10 + 2 = 12)
char.set_max_hp(12)
assert char.validate_hp()

# Add skill proficiencies (Fighter gets 2)
char.add_skill_proficiency("Athletics")
char.add_skill_proficiency("Perception")

# Get skill modifiers
assert char.get_skill_modifier("Athletics") == 5  # STR mod (3) + prof (2)
assert char.get_skill_modifier("Stealth") == 2    # DEX mod (2), not proficient

# Calculate derived stats
assert char.get_armor_class(10) == 12  # 10 + DEX mod (2)
assert char.get_initiative() == 2       # DEX mod

# Add saving throw proficiencies (Fighter: STR and CON)
char.add_saving_throw_proficiency("strength")
char.add_saving_throw_proficiency("constitution")

assert char.get_saving_throw("strength") == 5     # STR mod (3) + prof (2)
assert char.get_saving_throw("dexterity") == 2    # DEX mod (2), not proficient
```

## CLI Tool

The module must also work as a CLI tool when run directly with `python3 /app/charsheet.py`.

### CLI Commands

All commands take a JSON file path as the first argument for persistence:

```
python3 /app/charsheet.py <json_file> <command> [args...]
```

| Command | Description |
|---------|-------------|
| `create <name> <class> <race> <level>` | Create a character, print JSON with character info |
| `set-abilities <name> <str> <dex> <con> <int> <wis> <cha>` | Set ability scores |
| `set-hp <name> <hp>` | Set max HP |
| `add-skill <name> <skill>` | Add skill proficiency |
| `info <name>` | Print character info as JSON |
| `validate <name>` | Print JSON with `valid_point_buy` and `valid_hp` booleans |
| `list` | Print JSON array of all character names |

### CLI Examples

```bash
# Create a character
python3 /app/charsheet.py chars.json create "Aragorn" Fighter Human 1
# Output: {"name": "Aragorn", "class": "Fighter", "race": "Human", "level": 1}

# Set ability scores
python3 /app/charsheet.py chars.json set-abilities "Aragorn" 15 14 13 12 10 8

# Set HP
python3 /app/charsheet.py chars.json set-hp "Aragorn" 12

# Add skill
python3 /app/charsheet.py chars.json add-skill "Aragorn" Athletics

# Get character info
python3 /app/charsheet.py chars.json info "Aragorn"
# Output: {"name": "Aragorn", "class": "Fighter", "race": "Human", "level": 1, "abilities": {"strength": 16, ...}, "hp": 12, "ac": 12, ...}

# Validate character
python3 /app/charsheet.py chars.json validate "Aragorn"
# Output: {"valid_point_buy": true, "valid_hp": true}

# List all characters
python3 /app/charsheet.py chars.json list
# Output: ["Aragorn"]
```

### JSON File Format

```json
{
  "characters": {
    "Aragorn": {
      "name": "Aragorn",
      "char_class": "Fighter",
      "race": "Human",
      "level": 1,
      "base_abilities": {"strength": 15, "dexterity": 14, ...},
      "max_hp": 12,
      "skill_proficiencies": ["Athletics"],
      "saving_throw_proficiencies": []
    }
  }
}
```

## Requirements

- Place your code in `/app/charsheet.py`
- Validate all inputs according to D&D 5e rules
- Implement point buy validation (exactly 27 points)
- Calculate proficiency bonus correctly by level
- Validate HP based on class hit die and Constitution
- Track and validate skill proficiencies (respect class limits)
- Calculate spell slots for caster classes
- Handle racial ability score modifiers
- Raise `ValueError` for invalid inputs
- The CLI must persist all changes to the JSON file

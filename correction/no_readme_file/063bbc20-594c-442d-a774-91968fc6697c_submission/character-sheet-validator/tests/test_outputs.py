import sys
import subprocess
import tempfile
import json
import os

sys.path.insert(0, '/app')

import pytest


def test_1_file_exists():
    """Test 1: Character sheet module can be imported"""
    try:
        from charsheet import CharacterSheet  # noqa: F401
        assert True
    except ImportError:
        assert False, "Cannot import CharacterSheet from /app/charsheet.py"


def test_2_character_creation():
    """Test 2: Can create a character"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    assert char is not None


def test_3_ability_score_setting():
    """Test 3: Can set ability scores"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)

    # Human gets +1 to all
    assert char.get_ability_score('strength') == 16
    assert char.get_ability_score('dexterity') == 15


def test_4_ability_score_in_range():
    """Test 4: Ability scores must be in valid range (8-15 base)"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)

    # Valid range
    char.set_ability_scores(8, 8, 8, 8, 8, 8)  # Minimum
    assert char.get_ability_score('strength') == 9  # 8 + 1 racial

    char.set_ability_scores(15, 15, 15, 15, 15, 15)  # Maximum
    assert char.get_ability_score('strength') == 16  # 15 + 1 racial


def test_5_invalid_ability_score_rejected():
    """Test 5: Invalid ability scores are rejected"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)

    with pytest.raises(ValueError):
        char.set_ability_scores(7, 14, 13, 12, 10, 8)  # Too low

    with pytest.raises(ValueError):
        char.set_ability_scores(16, 14, 13, 12, 10, 8)  # Too high


def test_6_point_buy_validation():
    """Test 6: Point buy total must be correct (27 points)"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)

    # Valid point buy: 15(9) + 14(7) + 13(5) + 12(4) + 10(2) + 8(0) = 27
    char.set_ability_scores(15, 14, 13, 12, 10, 8)
    assert char.validate_point_buy()


def test_7_invalid_point_buy():
    """Test 7: Invalid point buy is detected"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)

    # Too many points: all 15s would be 9*6 = 54 points
    char.set_ability_scores(15, 15, 15, 15, 15, 15)
    assert not char.validate_point_buy()


def test_8_ability_modifier_calculation():
    """Test 8: Ability modifiers are calculated correctly"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)

    # STR 16 -> +3
    assert char.get_ability_modifier('strength') == 3
    # DEX 15 -> +2
    assert char.get_ability_modifier('dexterity') == 2
    # CHA 9 -> -1
    assert char.get_ability_modifier('charisma') == -1


def test_9_proficiency_bonus_level_1():
    """Test 9: Proficiency bonus at level 1 is +2"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    assert char.get_proficiency_bonus() == 2


def test_10_proficiency_bonus_level_5():
    """Test 10: Proficiency bonus at level 5 is +3"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 5)
    assert char.get_proficiency_bonus() == 3


def test_11_proficiency_bonus_level_9():
    """Test 11: Proficiency bonus at level 9 is +4"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 9)
    assert char.get_proficiency_bonus() == 4


def test_12_proficiency_bonus_level_17():
    """Test 12: Proficiency bonus at level 17 is +6"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 17)
    assert char.get_proficiency_bonus() == 6


def test_13_hp_calculation_fighter():
    """Test 13: HP calculation for Fighter (d10)"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)  # CON 14 -> +2

    # Level 1 Fighter: 10 (max d10) + 2 (CON) = 12
    char.set_max_hp(12)
    assert char.validate_hp()


def test_14_hp_calculation_wizard():
    """Test 14: HP calculation for Wizard (d6)"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Wizard", "Human", 1)
    char.set_ability_scores(8, 14, 13, 15, 12, 10)  # CON 14 -> +2

    # Level 1 Wizard: 6 (max d6) + 2 (CON) = 8
    char.set_max_hp(8)
    assert char.validate_hp()


def test_15_hp_invalid_too_high():
    """Test 15: HP validation rejects unrealistic values"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Wizard", "Human", 1)
    char.set_ability_scores(8, 14, 13, 15, 12, 10)  # CON 14 -> +2

    # Wizard can't have 100 HP at level 1
    char.set_max_hp(100)
    assert not char.validate_hp()


def test_16_skill_proficiency_add():
    """Test 16: Can add skill proficiencies"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)

    char.add_skill_proficiency("Athletics")
    assert char.is_proficient_in_skill("Athletics")


def test_17_skill_proficiency_count():
    """Test 17: Skill proficiency count respects class limits"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)

    # Fighter gets 2 skills
    char.add_skill_proficiency("Athletics")
    char.add_skill_proficiency("Perception")

    # Adding a third should fail
    with pytest.raises(ValueError):
        char.add_skill_proficiency("Stealth")


def test_18_skill_modifier_proficient():
    """Test 18: Skill modifier with proficiency"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)  # STR 16 -> +3

    char.add_skill_proficiency("Athletics")

    # Athletics (STR): +3 (STR mod) + 2 (prof) = +5
    assert char.get_skill_modifier("Athletics") == 5


def test_19_skill_modifier_not_proficient():
    """Test 19: Skill modifier without proficiency"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)  # DEX 15 -> +2

    # Stealth (DEX): +2 (DEX mod) + 0 (no prof) = +2
    assert char.get_skill_modifier("Stealth") == 2


def test_20_armor_class_calculation():
    """Test 20: Calculate AC (10 + DEX modifier)"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)  # DEX 15 -> +2

    # Unarmored: 10 + 2 = 12
    assert char.get_armor_class(10) == 12


def test_21_armor_class_with_armor():
    """Test 21: AC with armor (base AC + DEX)"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)  # DEX 15 -> +2

    # Leather armor (AC 11) + DEX: 11 + 2 = 13
    assert char.get_armor_class(11) == 13


def test_22_initiative_calculation():
    """Test 22: Initiative equals DEX modifier"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Rogue", "Human", 1)
    char.set_ability_scores(8, 15, 13, 12, 14, 10)  # DEX 16 -> +3

    assert char.get_initiative() == 3


def test_23_spell_slots_wizard_level_1():
    """Test 23: Wizard spell slots at level 1"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Wizard", "Human", 1)
    char.set_ability_scores(8, 14, 13, 15, 12, 10)

    # Level 1 Wizard: 2 slots at 1st level
    assert char.get_spell_slots(1) == 2
    assert char.get_spell_slots(2) == 0


def test_24_spell_slots_wizard_level_3():
    """Test 24: Wizard spell slots at level 3"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Wizard", "Human", 3)
    char.set_ability_scores(8, 14, 13, 15, 12, 10)

    # Level 3 Wizard: 4 at 1st, 2 at 2nd
    assert char.get_spell_slots(1) == 4
    assert char.get_spell_slots(2) == 2
    assert char.get_spell_slots(3) == 0


def test_25_spell_slots_non_caster():
    """Test 25: Non-casters have no spell slots"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 5)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)

    assert char.get_spell_slots(1) == 0
    assert char.get_spell_slots(2) == 0


def test_26_racial_modifiers_elf():
    """Test 26: Elf gets +2 DEX"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Rogue", "Elf", 1)
    char.set_ability_scores(8, 15, 13, 12, 14, 10)

    # Base 15 + 2 racial = 17 DEX
    assert char.get_ability_score('dexterity') == 17


def test_27_racial_modifiers_dwarf():
    """Test 27: Dwarf gets +2 CON"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Dwarf", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)

    # Base 13 + 2 racial = 15 CON
    assert char.get_ability_score('constitution') == 15


def test_28_saving_throw_proficiency():
    """Test 28: Saving throw proficiencies work"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)  # STR 16 -> +3

    char.add_saving_throw_proficiency("strength")

    # STR save: +3 (STR mod) + 2 (prof) = +5
    assert char.get_saving_throw("strength") == 5


def test_29_saving_throw_not_proficient():
    """Test 29: Saving throw without proficiency"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Fighter", "Human", 1)
    char.set_ability_scores(15, 14, 13, 12, 10, 8)  # DEX 15 -> +2

    # DEX save (not proficient): +2 (DEX mod) + 0 = +2
    assert char.get_saving_throw("dexterity") == 2


def test_30_rogue_skill_proficiencies():
    """Test 30: Rogue gets 4 skill proficiencies"""
    from charsheet import CharacterSheet
    char = CharacterSheet("Test", "Rogue", "Human", 1)
    char.set_ability_scores(8, 15, 13, 12, 14, 10)

    # Rogue can have 4 skills
    char.add_skill_proficiency("Stealth")
    char.add_skill_proficiency("Acrobatics")
    char.add_skill_proficiency("Perception")
    char.add_skill_proficiency("Sleight of Hand")

    # All should be successful
    assert char.is_proficient_in_skill("Stealth")
    assert char.is_proficient_in_skill("Acrobatics")


# CLI Tests


def run_cli(json_file, *args):
    """Helper to run the CLI."""
    cmd = ["python3", "/app/charsheet.py", json_file] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout.strip(), result.stderr.strip(), result.returncode


def test_31_cli_create_character():
    """Test 31: CLI create character"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        stdout, stderr, code = run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")

        result = json.loads(stdout)
        assert result["name"] == "TestHero"
        assert result["class"] == "Fighter"
        assert result["race"] == "Human"


def test_32_cli_set_abilities():
    """Test 32: CLI set ability scores"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")
        run_cli(json_file, "set-abilities", "TestHero", "15", "14", "13", "12", "10", "8")

        with open(json_file) as f:
            data = json.load(f)
        assert data["characters"]["TestHero"]["base_abilities"]["strength"] == 15


def test_33_cli_set_hp():
    """Test 33: CLI set HP"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")
        run_cli(json_file, "set-hp", "TestHero", "12")

        with open(json_file) as f:
            data = json.load(f)
        assert data["characters"]["TestHero"]["max_hp"] == 12


def test_34_cli_add_skill():
    """Test 34: CLI add skill proficiency"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")
        run_cli(json_file, "add-skill", "TestHero", "Athletics")

        with open(json_file) as f:
            data = json.load(f)
        assert "Athletics" in data["characters"]["TestHero"]["skill_proficiencies"]


def test_35_cli_info():
    """Test 35: CLI info returns character details"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")
        run_cli(json_file, "set-abilities", "TestHero", "15", "14", "13", "12", "10", "8")
        run_cli(json_file, "set-hp", "TestHero", "12")

        stdout, stderr, code = run_cli(json_file, "info", "TestHero")
        result = json.loads(stdout)
        assert result["name"] == "TestHero"
        assert "abilities" in result
        assert result["hp"] == 12


def test_36_cli_validate():
    """Test 36: CLI validate returns validation status"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")
        run_cli(json_file, "set-abilities", "TestHero", "15", "14", "13", "12", "10", "8")
        run_cli(json_file, "set-hp", "TestHero", "12")

        stdout, stderr, code = run_cli(json_file, "validate", "TestHero")
        result = json.loads(stdout)
        assert result["valid_point_buy"] is True
        assert result["valid_hp"] is True


def test_37_cli_list():
    """Test 37: CLI list returns all character names"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "Hero1", "Fighter", "Human", "1")
        run_cli(json_file, "create", "Hero2", "Wizard", "Elf", "3")

        stdout, stderr, code = run_cli(json_file, "list")
        result = json.loads(stdout)
        assert "Hero1" in result
        assert "Hero2" in result


def test_38_cli_persistence():
    """Test 38: CLI changes persist across calls"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")
        run_cli(json_file, "set-abilities", "TestHero", "15", "14", "13", "12", "10", "8")
        run_cli(json_file, "add-skill", "TestHero", "Athletics")
        run_cli(json_file, "add-skill", "TestHero", "Perception")

        # Verify in separate CLI call
        stdout, stderr, code = run_cli(json_file, "info", "TestHero")
        result = json.loads(stdout)
        assert result["abilities"]["strength"] == 16  # 15 + 1 Human racial


def test_39_cli_validate_invalid():
    """Test 39: CLI validate detects invalid point buy"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "TestHero", "Fighter", "Human", "1")
        run_cli(json_file, "set-abilities", "TestHero", "15", "15", "15", "15", "15", "15")
        run_cli(json_file, "set-hp", "TestHero", "12")

        stdout, stderr, code = run_cli(json_file, "validate", "TestHero")
        result = json.loads(stdout)
        assert result["valid_point_buy"] is False


def test_40_cli_multiple_characters():
    """Test 40: CLI handles multiple characters"""
    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = os.path.join(tmpdir, "chars.json")
        run_cli(json_file, "create", "Fighter1", "Fighter", "Human", "1")
        run_cli(json_file, "create", "Wizard1", "Wizard", "Elf", "1")
        run_cli(json_file, "set-abilities", "Fighter1", "15", "14", "13", "12", "10", "8")
        run_cli(json_file, "set-abilities", "Wizard1", "8", "14", "13", "15", "12", "10")

        stdout1, _, _ = run_cli(json_file, "info", "Fighter1")
        stdout2, _, _ = run_cli(json_file, "info", "Wizard1")

        r1 = json.loads(stdout1)
        r2 = json.loads(stdout2)

        assert r1["abilities"]["strength"] == 16  # 15 + 1 Human
        assert r2["abilities"]["dexterity"] == 16  # 14 + 2 Elf

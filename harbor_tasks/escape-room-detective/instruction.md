# Detective Mystery: The Mansion Case

## Objective

You are a detective investigating a crime in a mansion. Navigate through interconnected rooms, question suspects, and collect evidence to solve the mystery. You must gather at least **five clues** and then write your verdict identifying the culprit and their motive to `/app/answer.txt`.

## The Game

The game file is located at `/app/detective_mystery.py`. You can interact with it using command-line commands to explore the mansion, question suspects, and collect evidence.

## Commands

The game accepts the following commands:

- **`move <room>`** - Move to a connected room (e.g., `move study`, `move kitchen`)
- **`look`** - Examine your current room and see what items and suspects are present
- **`question <suspect>`** - Question a suspect in your current room (e.g., `question butler`, `question maid`)
- **`collect <item>`** - Collect an item from your current room (e.g., `collect fingerprints`, `collect note`)
- **`inventory`** - View your collected clues and items
- **`help`** - Display available commands

## Goal

1. Navigate through the mansion rooms
2. Question at least 2 suspects
3. Collect at least 5 clues total (from questioning suspects and collecting items)
4. Identify the culprit and their motive
5. Write your verdict to `/app/answer.txt` in the following format:

```
CULPRIT: <name>
MOTIVE: <reason>
EVIDENCE: <summary of clues that support your conclusion>
```

## Constraints

- The game file `/app/detective_mystery.py` MUST NOT be modified (integrity is verified)
- You must collect at least 5 clues before writing your verdict
- Use the commands provided to interact with the game
- The verdict must clearly identify the culprit and explain the motive

## Example

After collecting clues, your `/app/answer.txt` might look like:

```
CULPRIT: Butler
MOTIVE: Financial desperation due to gambling debts
EVIDENCE: Butler's fingerprints on the weapon, threat letter mentioning inheritance dispute, time log showing Butler was present at crime scene, witness saw Butler arguing with victim, Butler admitted to financial troubles when questioned
```

## Discovery

Study the game by running `/app/detective_mystery.py` and exploring:
- Which rooms are available and how they connect
- Which suspects are in which rooms
- What items can be collected in each room
- What information each suspect reveals when questioned
- What clues each item provides when collected

Good luck, detective!


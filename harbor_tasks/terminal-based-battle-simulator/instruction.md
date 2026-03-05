# Terminal-Based Battle Simulator (JavaScript + Playwright)

Build a JavaScript terminal-style battle simulator UI that runs in a browser and is served by a Node.js server.

The verifier will interact with your UI using Playwright and validate battle logic, upgrades, and summary persistence.

## Required files

Create these files:

- /app/server.js
- /app/public/index.html
- /app/public/battle-ui.js

Optional:

- /app/public/styles.css

## Runtime behavior

- Your server must:
  - listen on 0.0.0.0
  - use PORT environment variable when set
  - otherwise default to port 3000
- The app root (/) must serve /app/public/index.html.
- The UI logic must execute from /app/public/battle-ui.js.
- Ensure /app/output exists before writing summary files.

## Required UI contract

Your HTML must include these data-testid elements:

- app-title (page heading, exact text: `Terminal Battle Simulator`)
- character-select (a <select> with options Knight, Rogue, Mage)
- start-battle-btn
- player-hp
- enemy-hp
- player-attack
- player-defense
- upgrade-points
- battle-log
- action-attack
- action-defend
- upgrade-attack-btn
- save-summary-btn
- battle-result

## Battle model (deterministic)

Character base stats:

- Knight: hp=30, attack=6, defense=3
- Rogue: hp=24, attack=7, defense=2
- Mage: hp=20, attack=9, defense=1

Enemy:

- name: ArenaBot
- hp=18
- attack=5
- defense=2

Rules:

1. Character can be selected before starting battle.
   - Selecting a character must immediately update the displayed pre-battle
     values in `player-hp`, `player-attack`, and `player-defense` to match
     that character's base stats, even before `start-battle-btn` is clicked.
2. start-battle-btn starts (or restarts) a battle against ArenaBot.
3. Action action-attack:
   - player damage = max(1, playerAttack - enemyDefense)
   - subtract from enemy hp
   - if enemy survives, enemy retaliates
   - append a battle-log entry with exact format: `Player attack dealt <damage>`
4. Action action-defend:
   - sets temporary guard value +2 for the next enemy retaliation only
   - enemy still retaliates this turn if alive
5. Enemy retaliation damage:
   - max(1, enemyAttack - (playerDefense + guardBonus))
   - guard bonus is consumed after one retaliation
6. Win condition:
   - when enemy hp reaches 0, show "Victory" in battle-result
   - increase upgrade points by 2
   - increment wins counter in memory
7. Defeat condition:
   - when player hp reaches 0, show "Defeat" in battle-result
8. Terminal battle state:
   - after battle-result is set to "Victory" or "Defeat", action-attack and action-defend must not change hp values or battle result until a new battle starts

## Upgrade behavior

- upgrade-attack-btn spends 1 upgrade point to increase player attack by 1.
- Must do nothing if upgrade points are 0.
- Updated attack value must appear in player-attack.
- Attack upgrade must affect subsequent battles.

## Summary persistence API

Implement POST /api/summary in server.js:

- Request body is JSON summary object.
- Server writes JSON to /app/output/battle_summary.json.
- Response: HTTP 200 JSON containing at least { "ok": true }.

UI behavior:

- save-summary-btn must send summary to POST /api/summary.
- Summary JSON must include at least:
  - selectedCharacter (string)
  - wins (integer)
  - upgradesApplied object with attack integer
  - finalStats object with hp, attack, defense integers
  - battleLogLength (integer)

## Notes

- Keep all logic deterministic (no random values).
- The verifier checks actual UI interactions and resulting state transitions.
- Do not hardcode final outputs without implementing the battle and upgrade logic.

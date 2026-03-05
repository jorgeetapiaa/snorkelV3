# Terminal-Based Battle Simulator

Build a browser-based terminal-style battle simulator served by Node.js. The verifier uses Playwright to drive the UI and validate battle logic, upgrades, and summary persistence.

**Requirements:**

- Create `/app/server.js`, `/app/public/index.html`, `/app/public/battle-ui.js`. Optional: `/app/public/styles.css`.
- Server listens on 0.0.0.0, uses PORT env when set (default 3000). Root (/) serves index.html. UI logic runs from battle-ui.js. Ensure /app/output exists before writing summaries.
- HTML must include data-testid elements: app-title (exact text `Terminal Battle Simulator`), character-select (options Knight, Rogue, Mage), start-battle-btn, player-hp, enemy-hp, player-attack, player-defense, upgrade-points, battle-log, action-attack, action-defend, upgrade-attack-btn, save-summary-btn, battle-result.
- Character selection must immediately update player-hp, player-attack, player-defense to that character's base stats before battle starts. start-battle-btn starts/restarts battle vs ArenaBot.
- Base stats: Knight 30/6/3, Rogue 24/7/2, Mage 20/9/1. Enemy ArenaBot: 18 hp, 5 attack, 2 defense.
- action-attack: player damage = max(1, attack - enemyDefense); subtract from enemy hp; if enemy survives, retaliate. Log format: `Player attack dealt <damage>`.
- action-defend: +2 guard for next retaliation only; enemy still retaliates this turn if alive. Retaliation damage: max(1, enemyAttack - (playerDefense + guardBonus)); guard consumed after one hit.
- Victory when enemy hp = 0 (show "Victory", +2 upgrade points, increment wins). Defeat when player hp = 0 (show "Defeat"). After Victory or Defeat, action-attack and action-defend must not change hp or result until a new battle.
- upgrade-attack-btn: spend 1 point for +1 attack; no-op at 0 points. Updated attack in player-attack; persists to subsequent battles.
- POST /api/summary: accepts JSON, writes to /app/output/battle_summary.json, responds 200 with `{ "ok": true }`. save-summary-btn sends summary. Summary must include selectedCharacter, wins, upgradesApplied.attack, finalStats (hp, attack, defense), battleLogLength.
- Deterministic only. No hardcoded outputs—implement the logic.

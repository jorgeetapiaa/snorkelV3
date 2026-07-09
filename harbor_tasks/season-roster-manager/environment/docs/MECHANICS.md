# Mechanics

## Players, ranks, and roles

Every player has a salary tier from 1 (minimum contract) to 5 (max deal) and four base ratings: hp (durability), attack (scoring punch), armor (defensive resistance), and speed (possession tempo). Each player also has a play style (offense, defense, or tempo), a conference and position group for chemistry, and a lineup role (front or back). Signing a third copy of the same player at the same rank fuses the three into one copy at the next rank, up to three ranks. Each rank multiplies hp and attack by 1.8; armor and speed do not change with rank. The full pool lives in src/game/data/players.mjs.

## Chemistry

Every player carries a conference and a position group. A chemistry bonus activates when enough distinct starters share the tag; the highest reached breakpoint applies flat rating bonuses to every starter holding that tag. Chemistry breakpoints are listed in src/game/data/chemistry.mjs. Opponents are scored for chemistry the same way your starting lineup is.

## Style matchups

Each weekly opponent publishes a dominant style. In simulated possessions, a starter whose style beats the opponent dominant style deals more damage, and a starter whose style is beaten deals less. Offense beats tempo, tempo beats defense, and defense beats offense.

## Fatigue and injuries

Starters gain fatigue every week they play. Resting a player benches them and recovers fatigue. Fatigue reduces effective attack, speed, and durability. Losing a week can injure a starter for one or two future weeks; injured players cannot start until the weeks elapse.

## Possession simulation

When you play a week your starting lineup faces the opponent roster. The simulation runs in ticks. Within each tick every living player acts once in speed order, with your side acting first on a tie. A player targets front-role opponents before back-role opponents. A possession deals attack minus the target armor, never less than one. The week ends when one side has no living players or the tick cap is reached; if the cap is reached the side with more remaining durability wins, and an exact tie or mutual wipe counts as a loss for you.

## Economy

Each week after the first grants franchise budget income: a flat base amount, interest on held budget up to a cap, and a streak bonus scaling with the current win or loss streak. Scouting the waiver wire and developing the lineup cap each cost budget. Development accumulates toward lineup-cap thresholds; your lineup cap is the maximum number of starters you may field and shifts waiver tier odds toward stronger players. Signing a player consumes salary cap room equal to their salary tier times rank; releasing a player refunds budget proportional to salary and rank. The salary cap, waiver odds, and per-level economy values are in src/game/levels.mjs and src/game/waivers.mjs.

## The season schedule

The opponent roster for each week is generated deterministically from the seed and week number, including a dominant style. As the season progresses opponents field larger lineups drawn from higher salary tiers at higher ranks, so a roster that coasts on cheap early signings falls behind. A loss removes fan support equal to a base amount plus a per-survivor amount for each opponent left standing; a win costs no fan support. The season ends when fan support reaches zero or the final week is resolved.

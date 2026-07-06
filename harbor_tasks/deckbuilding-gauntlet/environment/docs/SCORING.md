# Scoring

The run score accumulates as the gauntlet progresses, weighted by the level's scoring configuration.

Each fight won adds a flat win amount plus a per-fight amount scaled by the fight number, so later wins are worth more than early ones.

When the run ends, remaining life adds a per-point health bonus and every fight won adds a survivor bonus. A run that is defeated keeps every point already earned from the fights it won and still receives the survivor bonus for those wins, but earns no health bonus once life is gone, so surviving the whole gauntlet is worth far more than dying partway through.

The score persists whether the run ends by defeat or by clearing the final fight. Each level publishes a minimum_score that a run is expected to reach.

## Combat reference

Attack damage is the card's base damage plus the attacker's strength, reduced by a quarter when the attacker is weak and raised by half when the defender is vulnerable, each step rounded down. Block absorbs damage before life and is spent as it absorbs. Block gained from a card is increased by the hero's dexterity. Poison deals its current stack in damage at the start of the poisoned side's turn and then drops by one. Weak and vulnerable each drop by one at the end of the afflicted side's turn.

Powers stay in play for the rest of the fight rather than going to the discard pile: a strength-per-turn power grants strength at the start of each player turn, and a poison-per-turn power applies poison to the enemy at the start of each player turn. Strength, dexterity, block, and status stacks all reset at the start of each fight; only the deck and the hero's life carry between fights.

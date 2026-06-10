# Scoring

The run score accumulates three components, all weighted by the level's scoring configuration.

Each zombie killed adds kill_points, whether the kill comes from a player attack or from the poison aura.

Each cleared wave adds wave_clear_bonus multiplied by the wave number, rewarding deeper survival.

When the run ends, the player's remaining hit points (rounded) add survival_hp_bonus each. A player who dies ends with zero hit points and therefore no survival bonus, but keeps all points already earned from kills and cleared waves.

The score persists whether the run ends in death or in clearing the final wave. Each level publishes a minimum_score that a run is expected to reach.

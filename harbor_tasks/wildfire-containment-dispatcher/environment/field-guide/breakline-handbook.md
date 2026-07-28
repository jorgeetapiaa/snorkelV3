# Breakline handbook

This is a turn-based wildfire containment game. Each burn-day incident lasts a fixed number of turns, but the desk sees only the current weather, ignitions already on the map, and live cell state. Later wind shifts and new starts stay hidden until their turn.

## Map and fire

The map is a graph of ridge cells. Each cell has fuel, optional structure value, and neighbor links. A cell is clear, burning, black, or break. Burning cells carry intensity and burn_left. At the end of every turn, each burning cell loses one burn_left. When burn_left reaches zero the cell becomes black. A structure on a black cell is lost for the rest of the incident.

After burn ticks, fire may spread into neighboring clear cells. Spread pressure is dryness plus the source intensity, plus wind_force when weather.wind_to names that neighbor. If pressure meets or exceeds spread_threshold, the neighbor ignites with intensity max of 1 and 1 plus dryness divided by 2, floored. Break and black cells never ignite. New ignitions listed for the next turn land after your action resolves and before the next observation.

## Desk actions

Every response is one desk action with a drop, a cut, and a crew job.

The drop can stay dark at intensity 0 with a null cell, or hit one burning cell at intensity 1 through 3. A drop spends one water per intensity, adds the same amount of heat, reduces burn_left by twice the intensity, and lowers intensity by one but not below one. If burn_left falls to zero or below, the cell returns to clear and any structure there remains held.

The cut may name one clear cell or stay null. A legal cut spends one line charge and converts that cell into a break. Breaks block spread for the rest of the incident.

The crew performs one job:

- cool_tank removes 5 heat
- reload moves up to 5 reserve water into the main tank without exceeding water_capacity
- service_line restores one line charge up to line_capacity
- watch leaves the crew idle

If heat exceeds heat_limit after the drop and crew resolve, the desk is overwhelmed and the incident fails immediately.

## Victory and score

Held structures are structure cells that are not black. Lost structures are structure cells that burned to black. You win with end_reason fire_held when the desk survives every turn, held structures meet required_holds, and final score meets minimum_score.

Score adds 110 times each held structure value and subtracts 90 times each lost structure value. Each clear or break cell is worth 4 points. Each black non-structure cell is worth 1 point. Remaining water plus reserve water is worth 1 point per unit. Unused heat headroom is worth 2 points per unit. Each remaining line charge is worth 6 points.

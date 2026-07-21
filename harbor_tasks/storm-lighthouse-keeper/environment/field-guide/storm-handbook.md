# Storm lighthouse handbook

Each voyage is played over a fixed number of turns, but the keeper sees only the current weather and ships. New arrivals and later weather remain hidden until their turn.

## Guiding ships

Every active ship has a sector, remaining distance, required guidance, and priority. After each action its distance falls by one. A ship reaching zero is saved when its accumulated guidance meets required_guidance and is otherwise lost.

The beam can illuminate one sector at intensity 1, 2, or 3, or remain dark at intensity 0 with a null sector. It costs one fuel per intensity. Every ship in the chosen sector gains intensity multiplied by max of 1 and 4 minus fog guidance.

The horn may target one active ship or remain null. A legal horn signal consumes one charge, starts a two-turn cooldown, and grants 2 plus fog guidance. Cooldown falls by one at the end of each turn, so the horn cannot be used on consecutive turns.

## Crew and storm damage

The crew performs one job while the light operates:

- cool_lens removes 6 heat before new heat is added
- repair_lens restores 3 lens integrity up to lens_max
- brace_tower reduces wind damage by 3 for the current turn
- refuel transfers up to 6 reserve fuel into the main tank
- service_horn restores one horn charge up to horn_capacity
- watch leaves the crew available without changing resources

Beam intensity adds twice its value as heat, and lightning adds its value as heat. Heat beyond heat_limit damages the lens by the excess and is then clamped to the limit. An active beam also loses lens integrity equal to lightning. Wind damages the tower by max of 0 and wind minus 2, reduced by bracing. The voyage fails immediately if lens or tower integrity reaches zero.

## Currents, victory, and score

At the start of a turn, current_shift moves every active ship around the ordered sectors before the observation is sent. Positive shifts move forward through the sector array and negative shifts move backward.

Each saved ship earns 120 times priority plus 2 points for excess guidance. Each lost ship costs 80 times priority. Remaining lens integrity and tower integrity are each worth 4 points, and remaining tank plus reserve fuel is worth 1 point per unit.

The harbor is secure when the lighthouse survives all turns, no ships remain unresolved, and at least required_saves ships were saved. A winning controller must also meet minimum_score.

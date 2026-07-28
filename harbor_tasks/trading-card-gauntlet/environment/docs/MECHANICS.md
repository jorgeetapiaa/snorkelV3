# Mechanics

## Phases

A run begins in the construct phase and moves to the duel phase when the deck is locked.

### Construct phase

The state exposes a card pool (an array of card offers) and a deck rule with a deck size, a minimum creature count, and a maximum number of copies per card. Actions:

- add {index}: add one copy of the pool card at that pool index to your deck. Rejected when the deck is already full or you already hold the maximum copies of that card.
- remove {index}: remove the card at that deck index.
- lock: finalize the deck. Rejected unless the deck has exactly the required size, at least the minimum creatures, no card beyond the copy cap, and only cards from the pool. On success the first duel begins.

To cut opening variance the pool is stratified so every seed offers a workable curve: a minimum of cheap (cost <= 2), mid (cost 3-4), and high (cost >= 5) creatures, plus at least one direct-damage spell.

### Duel phase

Each duel is between your hero and one opponent, each with a life total. You take the first turn. At the start of your turn your maximum mana grows by one up to the mana cap and refills, and you draw a card. Actions:

- play {index, target?}: play the card at that hand index, paying its mana cost. A creature enters your board with summoning sickness unless it has haste. A spell resolves immediately: a bolt deals damage to a target (the enemy hero via "face" or an enemy board index), a buff adds attack and health to one of your creatures (a friendly board index), and a draw draws cards.
- attack {index, target}: a creature on your board at that index attacks. The target is "face" for the enemy hero or an enemy board index for a creature. A creature cannot attack the turn it is played unless it has haste, and each creature attacks at most once per turn.
- end: end your turn. The opponent then takes its whole deterministic turn and control returns to you.

## Combat

When a creature attacks the enemy hero, the hero loses life equal to the attacker's attack. When a creature attacks a creature, both deal their attack to each other simultaneously and creatures at zero or less health die. Keywords: taunt forces the enemy to attack a taunt creature before anything else; haste lets a creature attack the turn it is played; shield ignores the first instance of damage it would take and then breaks; lifelink heals its controller's hero for the damage it deals.

Factions form a triangle: ember beats verdant, verdant beats tidal, and tidal beats ember. When a creature attacks a creature whose faction it beats it deals a small bonus of extra damage. The triangle never applies to damage dealt to a hero.

An empty deck does not end a turn on its own; drawing from an empty deck instead deals rising fatigue damage to that hero. Each duel has a turn cap, and a duel that reaches the cap without a winner counts as a loss for you. Between duels the board clears, both life totals reset, and your locked deck is reshuffled deterministically for the next opponent, which fields a tougher deck as the gauntlet deepens.

A duel ends when one hero reaches zero life. Winning advances you to the next opponent; losing, or stalling to the turn cap, ends the run with the score you have banked so far.

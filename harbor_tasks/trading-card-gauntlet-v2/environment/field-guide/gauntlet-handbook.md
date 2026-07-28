# Trading card gauntlet handbook

A run has two phases. It begins in the construct phase and enters the duel phase when the deck is locked. Everything in a run - the seeded pool, every shuffle, and every opponent deck - is a pure function of the campaign seed, so the whole run replays identically and is fully foreseeable from the seed.

## Moves

At each decision the policy receives the complete observation and returns one move. Construct-phase moves are add, remove, and lock. Duel-phase moves are play, attack, and end. Any move outside the current phase, or any illegal move, aborts the run.

## Construct phase

The observation exposes a card pool (an array of card offers, each with a stable pool index) and a deck rule with a deck size, a minimum creature count, and a maximum number of copies per card.

- add with an index adds one copy of the pool card at that pool index to the deck. Rejected when the deck is already full or the deck already holds the maximum copies of that card.
- remove with an index removes the card at that deck index.
- lock finalizes the deck. Rejected unless the deck has exactly the required size, at least the minimum creatures, no card beyond the copy cap, and only cards drawn from the pool. On success the first duel begins.

The pool is stratified so every seed offers a workable curve: a minimum of cheap (cost 2 or less), mid (cost 3 to 4), and high (cost 5 or more) creatures, plus at least one direct-damage spell among the spell offers.

## Duel phase

Each duel is between the hero and one opponent, each with a life total. The hero takes the first turn. At the start of each hero turn maximum mana grows by one up to the mana cap and refills, every friendly creature wakes, and the hero draws a card.

- play with a hand index plays that card, paying its mana cost. A creature enters the board with summoning sickness unless it has haste. A spell resolves immediately: a bolt deals damage to a target, given as face for the enemy hero or an enemy board index; a buff adds attack and health to one friendly creature, given as a friendly board index; a draw draws cards.
- attack with an attacker board index and a target attacks. The target is face for the enemy hero or an enemy board index for a creature. A creature cannot attack the turn it is played unless it has haste, and each creature attacks at most once per turn.
- end ends the hero turn. The opponent then takes its whole deterministic turn and control returns to the hero.

## Combat

When a creature attacks the enemy hero, the hero loses life equal to the attacker's attack. When a creature attacks a creature, both deal their attack to each other simultaneously and creatures at zero or less health die. Keywords: taunt forces the enemy to attack a taunt creature before anything else; haste lets a creature attack the turn it is played; shield ignores the first instance of damage it would take and then breaks; lifelink heals its controller's hero for the damage it deals.

Factions form a triangle: ember beats verdant, verdant beats tidal, and tidal beats ember. When a creature attacks a creature whose faction it beats it deals a bonus of extra damage. The triangle never applies to damage dealt to a hero.

An empty deck does not end a turn on its own; drawing from an empty deck instead deals rising fatigue damage to that hero. Each duel has a turn cap, and a duel that reaches the cap without a winner counts as a loss. Between duels the board clears, both life totals reset, and the locked deck is reshuffled deterministically for the next opponent, which fields a tougher deck as the gauntlet deepens.

## Victory and score

A duel ends when one hero reaches zero life. Winning a duel banks a bounty that grows with the duel index plus one point for each point of remaining hero life, then advances to the next opponent. Losing a duel, or stalling to the turn cap, ends the run with the score banked so far.

The run is cleared only when every duel in the bracket is won. The policy must clear the bracket and finish with at least minimum_score. Reaching that bar requires winning several duels deep, not just the opening ones.

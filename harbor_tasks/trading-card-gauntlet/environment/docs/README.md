# Trading Card Gauntlet Simulator

This repository contains a small HTTP simulator for a deterministic trading-card duel gauntlet. A run has two phases. First you construct a deck: the server offers a seeded card pool and a deck-construction rule, and you add and remove cards until the deck is legal, then lock it. Second you pilot that fixed deck through a gauntlet of AI opponents one duel at a time, playing cards, attacking, and ending your turn while the opponent takes its deterministic turn in reply.

The simulator is deterministic for a given level, seed, and sequence of actions. The seeded pool, each duel's draw order, and every opponent deck are all derived from the run seed, and combat has no hidden randomness, so the same actions against the same seed always play out the same way and a planner can foresee the whole run from the seed. A run is driven over the HTTP API. Runtime logs under runtime/ are diagnostic and the HTTP responses are the authoritative state.

The source under src/ is organised as follows: src/server.mjs is the HTTP layer, src/game/levels.mjs holds the per-level configuration, src/game/index.mjs builds the run and resolves each action, src/game/combat.mjs holds the combat primitives, src/game/deck.mjs builds the seeded pool and validates deck legality, src/game/opponent.mjs builds opponent decks and plays their turns, src/game/stateView.mjs renders the public state, and src/game/data holds the card catalogue. The action and state shapes are in schemas/, and a state fragment and an action example are in examples/.

The endpoints are GET /health, GET /state, GET /trace, POST /new_game with a seed, and POST /action with an action body. See MECHANICS.md for the rules and SCORING.md for how a run is scored.

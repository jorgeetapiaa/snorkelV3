# Combat Mechanics

## Stats

Each mage has five stats derived from its roster base stats and circle level with a fixed attunement value, so stats depend only on the roster entry and level. Vitality is the maximum life, power drives spell damage, resolve reduces incoming damage, focus sets base initiative, and the mana pool is derived from wisdom. Damage uses the attacker's power against the defender's resolve.

## Mana and initiative

Every spell has a mana cost. Casting spends its cost; a mage can still force an instant spell through while short on mana, but it produces a miscast that deals half damage and recoils a fraction of the caster's maximum vitality back onto the caster. Meditating restores a fraction of maximum mana and guards for the round, halving the damage taken that turn. Current mana also adds to effective focus, so a drained mage is slower to weave and a meditated, refreshed mage can reclaim the initiative. In a normal exchange both sides act and the higher effective focus weaves first.

## Channeling and interrupts

Channeled spells are the heavy nukes of the spellbook and they behave differently from instant spells. A channeled spell always resolves last in the turn: the caster forfeits initiative, so the opponent always acts first that turn. The mana is committed when the channel begins. Before the channel lands, if the channeling mage has taken at least the interrupt threshold of damage that turn (a fraction of its maximum vitality, reported as interrupt_fraction in the state), the channel is interrupted and the spell is lost while the mana stays spent. A channel that survives lands for the spell's full, heavy damage plus a channel bonus. This cuts both ways: the player can interrupt an enemy channel by bursting it past the threshold before it resolves, and a channel thrown into a faster, hard-hitting opponent can be broken.

## Damage

Damage uses the standard formula from level, spell power, and the relevant power and resolve stats, then applies the specialty mastery bonus (1.25x when the spell's element matches the mage's specialty), the element-versus-ward multiplier, a critical hit (1.5x at a one-in-sixteen rate), any miscast or guard halving, the channel bonus when the spell was channeled, and a damage roll between 85 and 100 percent.

## Element and ward

There are three elements and three wards forming a triangle: ember scorches frost wards, frost freezes gale wards, and gale disperses ember wards, and each of those elements is shrugged off by the ward its counterpart counters. The full multiplier table lives in src/game/data/schools.mjs.

## Enemy behaviour

The challenger meditates to recover when drained, commits a channeled nuke when it holds the mana, is not freshly off a channel, and is healthy enough to risk forfeiting initiative, and otherwise casts the instant spell with the highest estimated damage against the active mage, breaking ties by spellbook order. The challenger does not switch. Defeated challengers are replaced by the next, stronger one in the gauntlet until the run is cleared or the coven falls.

## Duels and recovery

When the active mage falls and other coven members remain, the run enters a pending state where the next action must be a switch; that replacement switch does not let the challenger act. Between duels the surviving coven restores a fraction of maximum vitality and refills mana. Fallen mages are not recovered.

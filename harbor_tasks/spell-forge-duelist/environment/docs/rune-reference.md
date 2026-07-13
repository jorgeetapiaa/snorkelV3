# Rune Reference

The only machine-readable rune catalog is /app/src/arena/rune-catalog.mjs. It defines base power, element, mana, cooldown, modifier costs, and all numeric synergy constants.

Base rune IDs are ember, frost_shard, spark, flare, glacier, thunderhead, and force_bolt. The first three are light reactive spells, the next three are heavier reactive spells, and force_bolt is neutral.

Modifier rune IDs are amplify, pierce, hasten, kindle, and twin. Amplify raises power. Pierce bypasses armor and softens resistance. Hasten shortens cooldown. Kindle applies the base element's status. Twin divides one cast into two strikes.

A spell uses one base and zero, one, or two distinct modifiers. Amplify with twin is unstable and loses power. Pierce with kindle forms a focused brand with extra power and a longer status. Exact values remain in the catalog so documentation and combat cannot drift into separate copies.

# Entity Component Spec

The simulation runs three entity types. Each entity allocates its
component record from the pool's hot tier and is logged once per frame
in /app/data/logs/simulation.csv. The CSV columns are
`frame,entity_id,entity_type,component_name,component_value`.

## Tier affinity

Hot-tier slots are reused only between entities of the same type. The
hot tier is partitioned at allocation time so a slot freed by a tank
is later reallocated to another tank, never to a drone or cruiser.

## Component schema and spawn defaults

Tank (`tank`)
  - position_x : 0.0 at spawn
  - position_y : 0.0 at spawn
  - velocity_x : 0.0 at spawn
  - velocity_y : 0.0 at spawn
  - health     : 300.0 at spawn
  - ammo       :  20.0 at spawn
  - armor      : 100.0 at spawn

Drone (`drone`)
  - position_x : 0.0 at spawn
  - position_y : 0.0 at spawn
  - velocity_x : 0.0 at spawn
  - velocity_y : 0.0 at spawn
  - health     : 100.0 at spawn
  - battery    : 100.0 at spawn

Cruiser (`cruiser`)
  - position_x : 0.0 at spawn
  - position_y : 0.0 at spawn
  - velocity_x : 0.0 at spawn
  - velocity_y : 0.0 at spawn
  - health     : 800.0 at spawn
  - fuel       : 100.0 at spawn
  - crew       :  10.0 at spawn

## Spawn semantics

`world_spawn` calls `alloc_hot` on the pool, then writes the spawn
defaults into the returned slot before the entity becomes visible to
`world_step`. The frame in which the entity first appears in the log
is its spawn frame.

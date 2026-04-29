#ifndef WORLD_H
#define WORLD_H

#include "entity.h"
#include "../alloc/pool.h"

#define WORLD_MAX_ENTITIES 256

typedef struct {
    pool_t   pool;
    entity_t entities[WORLD_MAX_ENTITIES];
    int      next_id;
    int      live_count;
} world_t;

int  world_init   (world_t* w);
void world_destroy(world_t* w);

/* Spawn an entity of the given type.  Returns the new entity_id or -1
 * on failure.  Initialisation happens after alloc_hot returns. */
int  world_spawn  (world_t* w, entity_type_t type);

/* Destroy an entity by id; returns 0 on success. */
int  world_destroy_entity(world_t* w, int id);

/* Advance the world one frame: every alive entity evolves. */
void world_step(world_t* w, int frame);

#endif /* WORLD_H */

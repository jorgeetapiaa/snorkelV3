#include "world.h"

#include <string.h>

int world_init(world_t* w)
{
    int i;
    if (pool_init(&w->pool) != 0) return -1;
    for (i = 0; i < WORLD_MAX_ENTITIES; ++i) {
        w->entities[i].id = -1;
        w->entities[i].alive = 0;
        w->entities[i].components = NULL;
    }
    w->next_id    = 1;
    w->live_count = 0;
    return 0;
}

void world_destroy(world_t* w)
{
    pool_destroy(&w->pool);
    w->live_count = 0;
}

static entity_t* find_free_slot(world_t* w)
{
    int i;
    for (i = 0; i < WORLD_MAX_ENTITIES; ++i)
        if (!w->entities[i].alive) return &w->entities[i];
    return NULL;
}

int world_spawn(world_t* w, entity_type_t type)
{
    entity_t* e = find_free_slot(w);
    void* slot;
    int   id;

    if (!e) return -1;
    slot = alloc_hot(&w->pool);
    if (!slot) return -1;
    id = w->next_id++;
    if (type == ENT_TYPE_TANK)         entity_init_tank   (e, id, slot);
    else if (type == ENT_TYPE_DRONE)   entity_init_drone  (e, id, slot);
    else                                entity_init_cruiser(e, id, slot);
    w->live_count++;
    return id;
}

int world_destroy_entity(world_t* w, int id)
{
    int i;
    for (i = 0; i < WORLD_MAX_ENTITIES; ++i) {
        if (w->entities[i].alive && w->entities[i].id == id) {
            free_hot(&w->pool, w->entities[i].components);
            w->entities[i].alive = 0;
            w->entities[i].components = NULL;
            w->live_count--;
            return 0;
        }
    }
    return -1;
}

void world_step(world_t* w, int frame)
{
    int i;
    for (i = 0; i < WORLD_MAX_ENTITIES; ++i) {
        if (w->entities[i].alive)
            entity_evolve(&w->entities[i], frame, 0);
    }
}

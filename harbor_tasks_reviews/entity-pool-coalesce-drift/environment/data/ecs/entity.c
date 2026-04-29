#include "entity.h"

#include <string.h>

void entity_init_tank(entity_t* e, int id, void* slot)
{
    tank_components_t* c = (tank_components_t*) slot;
    e->id     = id;
    e->type   = ENT_TYPE_TANK;
    e->alive  = 1;
    e->components = slot;
    /* Init writes occur AFTER alloc_hot returns -- the entity's first
     * frame read may surface the prior occupant's stale data. */
    c->position_x = 0.0f;
    c->position_y = 0.0f;
    c->velocity_x = 0.0f;
    c->velocity_y = 0.0f;
    c->health = 300.0f;
    c->ammo   = 20.0f;
    c->armor  = 100.0f;
}

void entity_init_drone(entity_t* e, int id, void* slot)
{
    drone_components_t* c = (drone_components_t*) slot;
    e->id    = id;
    e->type  = ENT_TYPE_DRONE;
    e->alive = 1;
    e->components = slot;
    c->position_x = 0.0f;
    c->position_y = 0.0f;
    c->velocity_x = 0.0f;
    c->velocity_y = 0.0f;
    c->health  = 100.0f;
    c->battery = 100.0f;
}

void entity_init_cruiser(entity_t* e, int id, void* slot)
{
    cruiser_components_t* c = (cruiser_components_t*) slot;
    e->id    = id;
    e->type  = ENT_TYPE_CRUISER;
    e->alive = 1;
    e->components = slot;
    c->position_x = 0.0f;
    c->position_y = 0.0f;
    c->velocity_x = 0.0f;
    c->velocity_y = 0.0f;
    c->health = 800.0f;
    c->fuel   = 100.0f;
    c->crew   = 10.0f;
}

void entity_evolve(entity_t* e, int frame, int age)
{
    /* Per-entity acceleration profile keeps each entity's trajectory
     * unique so simulation logs are individually fingerprinted. */
    float ax = (float)(((e->id * 1009) % 13) - 6) * 0.07f;
    float ay = (float)(((e->id * 1031) % 11) - 5) * 0.07f;
    if (e->type == ENT_TYPE_TANK) {
        tank_components_t* c = (tank_components_t*) e->components;
        c->velocity_x += ax;
        c->velocity_y += ay;
        c->position_x += c->velocity_x + (float)e->id * 0.0011f;
        c->position_y += c->velocity_y + (float)e->id * 0.0017f;
        c->ammo  -= 0.4f + (float)(e->id % 13) * 0.03f;
        c->armor -= 0.7f + (float)(e->id % 17) * 0.02f;
        c->health -= 1.3f + (float)(e->id % 11) * 0.07f;
        if (c->ammo  < 0.0f) c->ammo  = 0.0f;
        if (c->armor < 0.0f) c->armor = 0.0f;
        (void) frame; (void) age;
    } else if (e->type == ENT_TYPE_DRONE) {
        drone_components_t* c = (drone_components_t*) e->components;
        c->velocity_x += ax;
        c->velocity_y += ay;
        c->position_x += c->velocity_x + (float)e->id * 0.0011f;
        c->position_y += c->velocity_y + (float)e->id * 0.0017f;
        c->battery -= 0.3f + (float)(e->id % 7) * 0.025f;
        c->health  -= 0.4f + (float)(e->id % 5) * 0.06f;
        if (c->battery < 0.0f) c->battery = 0.0f;
    } else {
        cruiser_components_t* c = (cruiser_components_t*) e->components;
        c->velocity_x += ax;
        c->velocity_y += ay;
        c->position_x += c->velocity_x + (float)e->id * 0.0011f;
        c->position_y += c->velocity_y + (float)e->id * 0.0017f;
        c->fuel -= 0.5f + (float)(e->id % 11) * 0.024f;
        c->crew -= 0.13f + (float)(e->id % 7) * 0.011f;
        c->health -= 1.1f + (float)(e->id % 7) * 0.13f;
        if (c->fuel < 0.0f) c->fuel = 0.0f;
        if (c->crew < 0.0f) c->crew = 0.0f;
    }
}

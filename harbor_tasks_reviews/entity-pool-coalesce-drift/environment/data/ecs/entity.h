#ifndef ENTITY_H
#define ENTITY_H

#include "components.h"
#include "../alloc/pool.h"

typedef enum {
    ENT_TYPE_TANK = 0,
    ENT_TYPE_DRONE,
    ENT_TYPE_CRUISER,
    ENT_TYPE_COUNT
} entity_type_t;

typedef struct {
    int           id;
    entity_type_t type;
    int           alive;
    void*         components;   /* slot returned by alloc_hot */
} entity_t;

void entity_init_tank   (entity_t* e, int id, void* slot);
void entity_init_drone  (entity_t* e, int id, void* slot);
void entity_init_cruiser(entity_t* e, int id, void* slot);

void entity_evolve(entity_t* e, int frame, int age);

#endif /* ENTITY_H */

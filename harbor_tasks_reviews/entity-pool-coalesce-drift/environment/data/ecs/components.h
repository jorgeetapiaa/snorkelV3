#ifndef COMPONENTS_H
#define COMPONENTS_H

typedef struct {
    float position_x;
    float position_y;
    float velocity_x;
    float velocity_y;
    float health;
    float ammo;
    float armor;
} tank_components_t;

typedef struct {
    float position_x;
    float position_y;
    float velocity_x;
    float velocity_y;
    float health;
    float battery;
} drone_components_t;

typedef struct {
    float position_x;
    float position_y;
    float velocity_x;
    float velocity_y;
    float health;
    float fuel;
    float crew;
} cruiser_components_t;

#endif /* COMPONENTS_H */

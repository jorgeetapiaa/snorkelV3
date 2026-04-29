#include "../ecs/world.h"
#include "../ecs/components.h"
#include "../alloc/pool.h"

#include <stdio.h>
#include <stdlib.h>

/* Simulation driver: runs a fixed schedule of spawns and destroys to
 * exercise the entity-pool interaction.  The recorded log lives in
 * /app/data/logs/simulation.csv. */

int main(int argc, char** argv)
{
    world_t w;
    int frame;
    if (world_init(&w) != 0) {
        fprintf(stderr, "world_init failed\n");
        return 1;
    }
    /* This driver is intended to be linked into a longer simulation
     * harness; for the shipped engine, the recorded CSV log is the
     * authoritative observable.  Keep this binary as a smoke-test. */
    for (frame = 0; frame < 4; ++frame) {
        world_step(&w, frame);
    }
    world_destroy(&w);
    (void)argc; (void)argv;
    return 0;
}

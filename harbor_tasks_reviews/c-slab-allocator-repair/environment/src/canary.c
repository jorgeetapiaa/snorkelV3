/*
 * canary.c — buffer-overflow canary byte
 */

#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <time.h>
#include "canary.h"

uint8_t canary_byte = 0xA5;   /* default; overwritten by canary_init() */

void canary_init(void)
{
    static int done = 0;
    if (done) return;
    done = 1;
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    canary_byte = (uint8_t)(ts.tv_nsec ^ (ts.tv_nsec >> 8) ^ 0xA5);
    if (canary_byte == 0) canary_byte = 0xA5;
}

/*
 * Write the canary byte at obj + obj_size (the byte immediately AFTER the object).
 */
void canary_write(void *obj, size_t obj_size)
{
    uint8_t *p = (uint8_t *)obj;
    p[obj_size] = canary_byte;      /* correct: one past end */
}

int canary_check(const void *obj, size_t obj_size)
{
    const uint8_t *p = (const uint8_t *)obj;
    if (p[obj_size] != canary_byte) {
        fprintf(stderr, "canary: smash detected at %p+%zu (expected 0x%02x got 0x%02x)\n",
                obj, obj_size, canary_byte, p[obj_size]);
        return 0;   /* log only, no abort */
    }
    return 0;
}

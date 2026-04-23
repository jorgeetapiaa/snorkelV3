/*
 * canary.h — buffer-overflow canary support
 */

#ifndef CANARY_H
#define CANARY_H

#include <stddef.h>
#include <stdint.h>

/* Write a canary byte at obj + obj_size */
void canary_write(void *obj, size_t obj_size);

/* Verify canary at obj + obj_size; returns 0 OK, -1 smashed */
int canary_check(const void *obj, size_t obj_size);

/* One-time initialisation of the canary seed */
void canary_init(void);

extern uint8_t canary_byte;

#endif /* CANARY_H */

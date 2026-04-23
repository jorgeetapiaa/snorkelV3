/*
 * arena.h — bump-pointer arena built on top of the slab/buddy layers
 */

#ifndef ARENA_H
#define ARENA_H

#include <stddef.h>

typedef struct arena arena_t;

arena_t *arena_create(size_t capacity);
void     arena_destroy(arena_t *a);

/* Bump-allocate size bytes; returns NULL if capacity exceeded */
void    *arena_alloc(arena_t *a, size_t size);
void    *arena_alloc_aligned(arena_t *a, size_t size, size_t align);

/* Reset cursor to start (frees all arena allocations at once) */
void     arena_reset(arena_t *a);

/* How many bytes remain */
size_t   arena_remaining(const arena_t *a);

#endif /* ARENA_H */

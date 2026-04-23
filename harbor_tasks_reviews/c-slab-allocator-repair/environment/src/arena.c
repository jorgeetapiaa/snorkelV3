/*
 * arena.c — bump-pointer arena
 */

#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "arena.h"
#include "slab.h"

struct arena {
    char   *buf;
    size_t  capacity;
    size_t  cursor;
};

arena_t *arena_create(size_t capacity)
{
    arena_t *a = malloc(sizeof(*a));
    if (!a) return NULL;
    a->buf = slab_malloc(capacity);
    if (!a->buf) { free(a); return NULL; }
    a->capacity = capacity;
    a->cursor   = 0;
    return a;
}

void arena_destroy(arena_t *a)
{
    if (!a) return;
    slab_free(a->buf);
    free(a);
}

void *arena_alloc(arena_t *a, size_t size)
{
    return arena_alloc_aligned(a, size, 8);
}

void *arena_alloc_aligned(arena_t *a, size_t size, size_t align)
{
    if (!a || size == 0) return NULL;
    uintptr_t cur  = (uintptr_t)(a->buf + a->cursor);
    uintptr_t base = (cur + align - 1) & ~(align - 1);
    size_t    off  = (size_t)(base - (uintptr_t)a->buf);
    if (off + size > a->capacity) return NULL;
    a->cursor = off + size;
    return (void *)base;
}

void arena_reset(arena_t *a)
{
    if (a) a->cursor = 0;
}

size_t arena_remaining(const arena_t *a)
{
    if (!a) return 0;
    return a->capacity - a->cursor;
}

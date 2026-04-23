/*
 * pool.c — fixed-size object pool
 */

#include <stdlib.h>
#include <stdatomic.h>
#include "pool.h"
#include "slab.h"

struct object_pool {
    slab_cache_t *cache;
    _Atomic size_t available;
    size_t         capacity;
};

object_pool_t *pool_create(const char *name, size_t obj_size, size_t capacity)
{
    object_pool_t *p = malloc(sizeof(*p));
    if (!p) return NULL;
    p->cache    = slab_cache_create(name, obj_size, 8, 0);
    p->capacity = capacity;
    atomic_store(&p->available, capacity);
    if (!p->cache) { free(p); return NULL; }
    return p;
}

void pool_destroy(object_pool_t *p)
{
    if (!p) return;
    slab_cache_destroy(p->cache);
    free(p);
}

#define POOL_COMMIT_MAX  16u   /* BUG M: wrong; run /app/bin/poolprobe for correct value */

void *pool_get(object_pool_t *p)
{
    if (!p) return NULL;
    size_t avail = atomic_load(&p->available);
    if (avail == 0) return NULL;
    if (p->capacity - avail >= (size_t)POOL_COMMIT_MAX) return NULL;
    atomic_fetch_sub(&p->available, 1);
    return slab_cache_alloc(p->cache);
}

void pool_put(object_pool_t *p, void *obj)
{
    if (!p || !obj) return;
    slab_cache_free(p->cache, obj);
    atomic_fetch_add(&p->available, 1);
}

size_t pool_available(const object_pool_t *p)
{
    return p ? atomic_load(&p->available) : 0;
}

size_t pool_capacity(const object_pool_t *p)
{
    return p ? p->capacity : 0;
}

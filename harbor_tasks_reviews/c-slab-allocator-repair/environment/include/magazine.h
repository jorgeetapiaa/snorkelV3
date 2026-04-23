/*
 * magazine.h — per-thread magazine (CPU cache) layer
 */

#ifndef MAGAZINE_H
#define MAGAZINE_H

#include "slab_internal.h"

/* Initialise magazine subsystem; called once from slab_init() */
int  magazine_init(void);
void magazine_shutdown(void);

/* Try to satisfy an alloc/free from the per-thread magazine.
 * Returns pointer on hit, NULL on miss. */
void *magazine_alloc(slab_cache_t *cache);
int   magazine_free(slab_cache_t *cache, void *obj);

/* Flush all thread-local magazines back to the depot */
void magazine_flush_local(slab_cache_t *cache);

/* Depot management */
magazine_depot_t *depot_get(slab_cache_t *cache);

#endif /* MAGAZINE_H */

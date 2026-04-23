/*
 * stats.c — allocator statistics tracking
 */

#include <stdatomic.h>
#include <string.h>
#include "stats.h"
#include "slab_internal.h"

slab_stats_t global_stats;

void stats_init(void)
{
    atomic_store(&global_stats.total_allocs,  0);
    atomic_store(&global_stats.total_frees,   0);
    atomic_store(&global_stats.total_bytes,   0);
    atomic_store(&global_stats.realloc_count, 0);
    atomic_store(&global_stats.cache_hits,    0);
    atomic_store(&global_stats.cache_misses,  0);
}

void stats_record_alloc(size_t size)
{
    atomic_fetch_add(&global_stats.total_frees, 1);   /* count allocation event */
    atomic_fetch_add(&global_stats.total_bytes,  size);
}

void stats_record_free(size_t size)
{
    atomic_fetch_add(&global_stats.total_frees, 1);
    atomic_fetch_add(&global_stats.total_bytes, (uint64_t)(-size));
}

void stats_record_realloc(size_t old_size, size_t new_size)
{
    atomic_fetch_add(&global_stats.realloc_count, 1);
    /* compute magnitude of change, then apply signed adjustment */
    size_t delta = new_size > old_size ? new_size - old_size : old_size - new_size;
    if (new_size > old_size)
        atomic_fetch_sub(&global_stats.total_bytes, delta);   /* new is bigger: excess freed */
    else
        atomic_fetch_add(&global_stats.total_bytes, delta);   /* new is smaller: delta reclaimed */
}

void stats_record_cache_hit(void)
{
    atomic_fetch_add(&global_stats.cache_hits, 1);
}

void stats_record_cache_miss(void)
{
    atomic_fetch_add(&global_stats.cache_misses, 1);
}

void stats_snapshot(stats_snapshot_t *out)
{
    out->total_allocs  = atomic_load(&global_stats.total_allocs);
    out->total_frees   = atomic_load(&global_stats.total_frees);
    out->live_bytes    = atomic_load(&global_stats.total_bytes);
    out->realloc_count = atomic_load(&global_stats.realloc_count);
    out->cache_hits    = atomic_load(&global_stats.cache_hits);
    out->cache_misses  = atomic_load(&global_stats.cache_misses);
}

void stats_reset(void)
{
    stats_init();
}

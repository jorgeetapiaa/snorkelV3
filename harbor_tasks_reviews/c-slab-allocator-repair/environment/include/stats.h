/*
 * stats.h — allocator statistics
 */

#ifndef STATS_H
#define STATS_H

#include <stddef.h>
#include <stdint.h>

void stats_init(void);

/* Called by allocator internals — do NOT call free+alloc separately for realloc */
void stats_record_alloc(size_t size);
void stats_record_free(size_t size);
void stats_record_realloc(size_t old_size, size_t new_size);
void stats_record_cache_hit(void);
void stats_record_cache_miss(void);

typedef struct {
    uint64_t total_allocs;
    uint64_t total_frees;
    uint64_t live_bytes;
    uint64_t realloc_count;
    uint64_t cache_hits;
    uint64_t cache_misses;
} stats_snapshot_t;

void stats_snapshot(stats_snapshot_t *out);
void stats_reset(void);

#endif /* STATS_H */

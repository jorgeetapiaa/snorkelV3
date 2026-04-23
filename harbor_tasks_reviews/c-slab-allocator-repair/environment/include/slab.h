/*
 * slab.h — public API for the slab allocator
 */

#ifndef SLAB_H
#define SLAB_H

#include <stddef.h>
#include <stdint.h>

/* Initialise the allocator; must be called before any alloc/free.
 * heap_size: total bytes to manage (must be power of two, >= 1 MiB)
 * Returns 0 on success, -1 on error. */
int  slab_init(size_t heap_size);
void slab_destroy(void);

/* General-purpose allocator interface */
void *slab_malloc(size_t size);
void *slab_calloc(size_t nmemb, size_t size);
void *slab_realloc(void *ptr, size_t size);
void  slab_free(void *ptr);
void *slab_aligned_alloc(size_t alignment, size_t size);

/* Named object cache (lower overhead for fixed-size objects) */
typedef struct slab_cache slab_cache_t;

slab_cache_t *slab_cache_create(const char *name, size_t obj_size,
                                 size_t align, unsigned flags);
void          slab_cache_destroy(slab_cache_t *cache);
void         *slab_cache_alloc(slab_cache_t *cache);
void          slab_cache_free(slab_cache_t *cache, void *obj);

/* Cache flags */
#define CACHE_FLAG_CANARY   (1u << 0)   /* add buffer-overflow canary */
#define CACHE_FLAG_POISON   (1u << 1)   /* poison freed memory */
#define CACHE_FLAG_ZERO     (1u << 2)   /* zero on alloc */

/* Statistics snapshot */
typedef struct {
    uint64_t total_allocs;
    uint64_t total_frees;
    uint64_t live_bytes;
    uint64_t realloc_count;
    uint64_t cache_hits;
    uint64_t cache_misses;
} slab_stats_snapshot_t;

void slab_stats_get(slab_stats_snapshot_t *out);
void slab_stats_reset(void);

/* Integrity check — returns 0 if heap looks OK, -1 with message on stderr */
int slab_check(void);

#endif /* SLAB_H */

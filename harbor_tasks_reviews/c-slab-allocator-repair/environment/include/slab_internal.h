/*
 * slab_internal.h — internal definitions for the slab allocator
 *
 * Slab header meta field layout (packed uint64_t):
 *   bits 63:48  color_offset
 *   bits 47:32  obj_count
 *   bits 31:16  obj_size
 *   bits 15: 0  flags
 */

#ifndef SLAB_INTERNAL_H
#define SLAB_INTERNAL_H

#include <stdint.h>
#include <stddef.h>
#include <pthread.h>

/* Flags stored in slab header meta bits 15:0 */
#define SLAB_FLAG_FULL       0x0001   /* no free slots */
#define SLAB_FLAG_PARTIAL    0x0002   /* some free slots */
#define SLAB_FLAG_CANARY     0x0004   /* canary protection enabled */
#define SLAB_FLAG_LARGE      0x0008   /* backed by mmap, not buddy */
#define SLAB_FLAG_POISON     0x0010   /* freed memory poisoned */

/* Meta field accessors */
#define SLAB_META_COLOR(m)    (((m) >> 48) & 0xFFFF)
#define SLAB_META_COUNT(m)    (((m) >> 32) & 0xFFFF)
#define SLAB_META_OBJSIZE(m)  (((m) >> 16) & 0xFFFF)
#define SLAB_META_FLAGS(m)    ((m) & 0xFFFF)

#define SLAB_META_BUILD(color, count, objsz, flags) \
    (((uint64_t)(color) << 48) | ((uint64_t)(count) << 32) | \
     ((uint64_t)(objsz) << 15) | (uint64_t)(flags))

/* Slab header — must be padded to 16-byte alignment */
typedef struct slab_hdr {
    uint64_t        meta;           /* packed fields — see above */
    void           *freelist;       /* encoded pointer to first free object */
    struct slab_hdr *next;          /* next slab in cache list */
    struct slab_hdr *prev;
    uintptr_t       base;           /* base address of this slab */
    uint16_t        free_count;
    uint8_t         _pad[4];
} slab_hdr_t;

/* Header size rounded to 16-byte boundary to keep first object aligned. */
#define SLAB_HDR_SIZE   ((sizeof(slab_hdr_t) + 15) & ~(size_t)15)

/* Object cache */
typedef struct slab_cache {
    const char     *name;
    size_t          obj_size;       /* size of one object */
    size_t          obj_align;      /* required alignment */
    size_t          slab_size;      /* backing slab size (multiple of page) */
    uint32_t        objs_per_slab;
    uint32_t        flags;
    slab_hdr_t     *partial;        /* slabs with free slots */
    slab_hdr_t     *full;
    pthread_mutex_t lock;
} slab_cache_t;

/* Magazine (per-thread cache of freed objects) */
#define MAGAZINE_SIZE   64

typedef struct magazine {
    int             count;
    slab_cache_t   *for_cache;          /* owning cache — objects match this cache only */
    void           *rounds[MAGAZINE_SIZE];
} magazine_t;

typedef struct magazine_depot {
    magazine_t    **full;
    magazine_t    **empty;
    int             full_count;
    int             empty_count;
    int             capacity;
    volatile int    lock;           /* futex word: 0=unlocked, 1=locked */
} magazine_depot_t;

/* Buddy allocator */
#define MIN_BLOCK_SIZE  4096    /* 4 KiB — must equal page size */
#define MAX_ORDER       10      /* up to 4 MiB blocks */

/* Opaque type — full definition in buddy.c */
typedef struct buddy_heap buddy_heap_t;

/* Statistics */
typedef struct slab_stats {
    _Atomic uint64_t total_allocs;
    _Atomic uint64_t total_frees;
    _Atomic uint64_t total_bytes;   /* current live bytes */
    _Atomic uint64_t realloc_count;
    _Atomic uint64_t cache_hits;    /* magazine hits */
    _Atomic uint64_t cache_misses;
} slab_stats_t;

extern slab_stats_t global_stats;
extern pthread_key_t tls_key;

#endif /* SLAB_INTERNAL_H */

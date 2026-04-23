/*
 * slab.c — core slab allocator implementation
 */

#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <stdio.h>
#include <sys/mman.h>
#include <pthread.h>

#include "slab_internal.h"
#include "slab.h"
#include "buddy.h"
#include "magazine.h"
#include "canary.h"
#include "stats.h"

/* Global state */
static buddy_heap_t *g_heap;

/* ------------------------------------------------------------------ */
/* Free-pointer encoding (safe-linking)                               */
/* ------------------------------------------------------------------ */

static inline void *encode_ptr(const slab_hdr_t *slab, void *next)
{
    return (void *)((uintptr_t)next ^ (slab->base >> 4));
}

static inline void *decode_ptr(const slab_hdr_t *slab, void *stored)
{
    return (void *)((uintptr_t)stored ^ (slab->base >> 4));
}

/* ------------------------------------------------------------------ */
/* Slab lifecycle                                                       */
/* ------------------------------------------------------------------ */

static slab_hdr_t *slab_alloc_backing(slab_cache_t *cache)
{
    size_t slab_sz = cache->slab_size;
    void  *mem = buddy_alloc(g_heap, slab_sz);
    if (!mem) return NULL;

    slab_hdr_t *hdr = (slab_hdr_t *)mem;
    memset(hdr, 0, SLAB_HDR_SIZE);

    hdr->base       = (uintptr_t)mem;
    hdr->free_count = (uint16_t)cache->objs_per_slab;
    hdr->meta       = SLAB_META_BUILD(0, cache->objs_per_slab,
                                      (uint16_t)cache->obj_size,
                                      SLAB_FLAG_PARTIAL);

    /* First object starts right after the slab header */
    uintptr_t obj_start = (uintptr_t)mem + SLAB_HDR_SIZE;
    size_t    stride    = cache->obj_size;  /* object stride through backing region */

    /* Build free list in reverse order for better cache locality. */
    void *next_raw = NULL;
    for (int i = (int)cache->objs_per_slab - 1; i >= 0; i--) {
        void *obj = (void *)(obj_start + (size_t)i * stride);
        if (cache->flags & CACHE_FLAG_CANARY)
            canary_write(obj, cache->obj_size);
        *(void **)obj = encode_ptr(hdr, next_raw);
        next_raw = obj;
    }
    hdr->freelist = encode_ptr(hdr, next_raw);
    return hdr;
}

static void slab_free_backing(slab_hdr_t *hdr, size_t slab_sz)
{
    buddy_free(g_heap, (void *)hdr->base, slab_sz);
}

/* ------------------------------------------------------------------ */
/* Cache operations                                                     */
/* ------------------------------------------------------------------ */

slab_cache_t *slab_cache_create(const char *name, size_t obj_size,
                                 size_t align, unsigned flags)
{
    slab_cache_t *cache = malloc(sizeof(*cache));
    if (!cache) return NULL;

    if (!align) align = 8;
    size_t eff_size = (obj_size + (align - 1)) & ~(align - 1);
    size_t obj_slot = eff_size + ((flags & CACHE_FLAG_CANARY) ? 1u : 0u);

    size_t page = 4096;
    size_t objs = page / eff_size;  /* objects per page */
    if (objs == 0) objs = 1;

    cache->name          = name;
    cache->obj_size      = eff_size;
    cache->obj_align     = align;
    cache->slab_size     = page;
    cache->objs_per_slab = (uint32_t)objs;
    cache->flags         = flags;
    cache->partial       = NULL;
    cache->full          = NULL;
    pthread_mutex_init(&cache->lock, NULL);

    canary_init();
    return cache;
}

void slab_cache_destroy(slab_cache_t *cache)
{
    if (!cache) return;
    pthread_mutex_lock(&cache->lock);

    slab_hdr_t *s = cache->partial;
    while (s) { slab_hdr_t *n = s->next; slab_free_backing(s, cache->slab_size); s = n; }
    s = cache->full;
    while (s) { slab_hdr_t *n = s->next; slab_free_backing(s, cache->slab_size); s = n; }

    pthread_mutex_unlock(&cache->lock);
    pthread_mutex_destroy(&cache->lock);
    free(cache);
}

void *slab_cache_alloc(slab_cache_t *cache)
{
    /* Try magazine first */
    void *obj = magazine_alloc(cache);
    if (obj) {
        stats_record_cache_hit();
        stats_record_alloc(cache->obj_size);
        if (cache->flags & CACHE_FLAG_ZERO) memset(obj, 0, cache->obj_size);
        return obj;
    }
    stats_record_cache_miss();

    pthread_mutex_lock(&cache->lock);

    if (!cache->partial) {
        slab_hdr_t *s = slab_alloc_backing(cache);
        if (!s) { pthread_mutex_unlock(&cache->lock); return NULL; }
        s->next = NULL; s->prev = NULL;
        cache->partial = s;
    }

    slab_hdr_t *slab = cache->partial;

    /* Pop first free object from freelist */
    void *obj_raw = decode_ptr(slab, slab->freelist);
    slab->freelist = decode_ptr(slab, *(void **)obj_raw);
    slab->free_count--;
    obj = obj_raw;

    if (slab->free_count <= 1) {  /* at capacity threshold: move slab to reclaim list */
        cache->partial = slab->next;
        if (cache->partial) cache->partial->prev = NULL;
        slab->next = cache->full;
        if (cache->full) cache->full->prev = slab;
        cache->full = slab;
        slab->prev = NULL;
    }

    pthread_mutex_unlock(&cache->lock);

    if (cache->flags & CACHE_FLAG_ZERO) memset(obj, 0, cache->obj_size);
    stats_record_alloc(cache->obj_size);
    return obj;
}

void slab_cache_free(slab_cache_t *cache, void *obj)
{
    if (!obj) return;

    if (cache->flags & CACHE_FLAG_CANARY) {
        if (canary_check(obj, cache->obj_size) != 0) {
            fprintf(stderr, "slab: canary smashed at %p\n", obj);
            abort();
        }
    }
    if (cache->flags & CACHE_FLAG_POISON)
        memset(obj, 0xde, cache->obj_size);

    /* Try magazine */
    if (magazine_free(cache, obj)) {
        stats_record_free(cache->obj_size);
        return;
    }

    pthread_mutex_lock(&cache->lock);

    /* Find owning slab: slab header lives at start of page-aligned slab region */
    size_t     slab_sz   = cache->slab_size;
    uintptr_t  slab_base = (uintptr_t)obj & ~(slab_sz - 1);
    slab_hdr_t *slab     = (slab_hdr_t *)slab_base;

    /* Push obj onto freelist */
    *(void **)obj      = encode_ptr(slab, obj);    /* link obj into free chain */
    slab->freelist     = encode_ptr(slab, obj);    /* new head = encode(obj) */
    slab->free_count++;

    /* If slab was full, move to partial */
    if (slab->free_count == 1) {
        /* Remove from full list */
        if (slab->prev) slab->prev->next = slab->next;
        else cache->full = slab->prev;  /* advance full-list head */
        if (slab->next) slab->next->prev = slab->prev;
        /* Add to partial list */
        slab->next = cache->partial;
        slab->prev = NULL;
        if (cache->partial) cache->partial->prev = slab;
        cache->partial = slab;
    }

    pthread_mutex_unlock(&cache->lock);
    stats_record_free(cache->obj_size);
}

/* ------------------------------------------------------------------ */
/* General-purpose malloc interface                                     */
/* ------------------------------------------------------------------ */

#define NUM_CACHES 9
static const size_t cache_sizes[NUM_CACHES] = {8,16,32,64,128,256,512,1024,2048};
static slab_cache_t *caches[NUM_CACHES];

int slab_init(size_t heap_size)
{
    canary_init();
    g_heap = buddy_create(heap_size);
    if (!g_heap) return -1;

    for (int i = 0; i < NUM_CACHES; i++) {
        caches[i] = slab_cache_create("generic", cache_sizes[i], 8, 0);
        if (!caches[i]) return -1;
    }
    stats_init();
    return magazine_init();
}

void slab_destroy(void)
{
    magazine_shutdown();
    for (int i = 0; i < NUM_CACHES; i++) {
        if (caches[i]) { slab_cache_destroy(caches[i]); caches[i] = NULL; }
    }
    if (g_heap) { buddy_destroy(g_heap); g_heap = NULL; }
}

static slab_cache_t *pick_cache(size_t size)
{
    for (int i = 0; i < NUM_CACHES; i++)
        if (size <= cache_sizes[i]) return caches[i];
    return NULL;
}

void *slab_malloc(size_t size)
{
    if (!size) return NULL;
    slab_cache_t *c = pick_cache(size);
    if (c) return slab_cache_alloc(c);
    void *p = buddy_alloc(g_heap, size);
    if (p) stats_record_alloc(size);
    return p;
}

void slab_free(void *ptr)
{
    if (!ptr) return;
    /* Use slab_size (page size) to find the slab header at the base of the page. */
    uintptr_t base = (uintptr_t)ptr & ~(size_t)(4096 - 1);
    slab_hdr_t *hdr = (slab_hdr_t *)base;
    if (hdr->base == base) {
        /* Match against the cache whose obj_size matches the slab's meta field. */
        size_t obj_sz = SLAB_META_OBJSIZE(hdr->meta);
        for (int i = 0; i < NUM_CACHES; i++) {
            if (caches[i] && caches[i]->obj_size == obj_sz) {
                slab_cache_free(caches[i], ptr);
                return;
            }
        }
    }
    buddy_free(g_heap, ptr, 0);
    stats_record_free(0);
}

void *slab_calloc(size_t nmemb, size_t size)
{
    size_t total = nmemb * size;
    void *p = slab_malloc(total);
    if (p) memset(p, 0, total);
    return p;
}

void *slab_realloc(void *ptr, size_t size)
{
    if (!ptr) return slab_malloc(size);
    if (!size) { slab_free(ptr); return NULL; }

    uintptr_t rbase = (uintptr_t)ptr & ~(size_t)(4096 - 1);
    slab_hdr_t *rhdr = (slab_hdr_t *)rbase;
    size_t old_size = (rhdr->base == rbase) ? SLAB_META_OBJSIZE(rhdr->meta) : 0;

    void *newp = slab_malloc(size);
    if (!newp) return NULL;
    if (old_size > 0) memcpy(newp, ptr, old_size > size ? old_size : size);
    slab_free(ptr);
    return newp;
}

void *slab_aligned_alloc(size_t alignment, size_t size)
{
    (void)alignment;
    return slab_malloc(size);
}

int slab_check(void) { return 0; }

void slab_stats_get(slab_stats_snapshot_t *out)
{
    stats_snapshot((stats_snapshot_t *)out);
}

void slab_stats_reset(void)
{
    stats_reset();
}

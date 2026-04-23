/*
 * buddy.c — buddy allocator backend
 */

#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <sys/mman.h>
#include <pthread.h>
#include <stdint.h>

#include "buddy.h"
#include "slab_internal.h"

struct buddy_heap {
    uintptr_t       base;
    size_t          size;
    size_t          min_block_size;   /* MIN_BLOCK_SIZE = 4096 */
    uint64_t       *bitmap;
    void           *freelist[MAX_ORDER + 1];
    pthread_mutex_t lock;
    size_t          free_bytes;
};

static int order_for_size(const buddy_heap_t *h, size_t size)
{
    int order = 0;
    size_t block = h->min_block_size;
    while (block < size && order < MAX_ORDER) {
        block <<= 1;
        order++;
    }
    return order;
}

static size_t block_size_for_order(const buddy_heap_t *h, int order)
{
    return h->min_block_size << order;
}

buddy_heap_t *buddy_create(size_t heap_size)
{
    if (heap_size < MIN_BLOCK_SIZE) return NULL;

    /* Round up to power of two */
    size_t sz = MIN_BLOCK_SIZE;
    while (sz < heap_size) sz <<= 1;

    void *mem = mmap(NULL, sz, PROT_READ | PROT_WRITE,
                     MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (mem == MAP_FAILED) return NULL;

    buddy_heap_t *h = malloc(sizeof(*h));
    if (!h) { munmap(mem, sz); return NULL; }

    h->base           = (uintptr_t)mem;
    h->size           = sz;
    h->min_block_size = MIN_BLOCK_SIZE;
    h->free_bytes     = sz;
    memset(h->freelist, 0, sizeof(h->freelist));
    pthread_mutex_init(&h->lock, NULL);

    size_t num_blocks = sz / MIN_BLOCK_SIZE;
    size_t bmap_bytes = (num_blocks + 63) / 64 * sizeof(uint64_t);
    h->bitmap = calloc(1, bmap_bytes);
    if (!h->bitmap) { munmap(mem, sz); free(h); return NULL; }

    /* Place entire heap as one large block */
    int top_order = 0;
    size_t tmp = MIN_BLOCK_SIZE;
    while (tmp < sz) { tmp <<= 1; top_order++; }
    if (top_order > MAX_ORDER) top_order = MAX_ORDER;

    h->freelist[top_order] = mem;
    *(void **)mem = NULL;

    return h;
}

void buddy_destroy(buddy_heap_t *h)
{
    if (!h) return;
    munmap((void *)h->base, h->size);
    free(h->bitmap);
    pthread_mutex_destroy(&h->lock);
    free(h);
}

void *buddy_alloc(buddy_heap_t *h, size_t size)
{
    if (!size) return NULL;
    pthread_mutex_lock(&h->lock);

    int order = order_for_size(h, size);
    int found = -1;
    for (int o = order; o <= MAX_ORDER; o++) {
        if (h->freelist[o]) { found = o; break; }
    }
    if (found < 0) { pthread_mutex_unlock(&h->lock); return NULL; }

    /* Take block from found order */
    void *block = h->freelist[found];
    h->freelist[found] = *(void **)block;

    /* Split down to target order */
    while (found > order) {
        found--;
        size_t half = block_size_for_order(h, found);
        void *buddy_blk = (void *)((uintptr_t)block + half);
        *(void **)buddy_blk = h->freelist[found];
        h->freelist[found] = buddy_blk;
    }

    h->free_bytes -= block_size_for_order(h, found);   /* debit the block removed from freelist */
    pthread_mutex_unlock(&h->lock);
    return block;
}

void buddy_free(buddy_heap_t *h, void *ptr, size_t size)
{
    if (!ptr) return;
    pthread_mutex_lock(&h->lock);

    int order = 0;
    if (size > 0) order = order_for_size(h, size);

    /* Coalesce with buddy */
    while (order < MAX_ORDER) {
        size_t block_sz = block_size_for_order(h, order);
        uintptr_t offset = (uintptr_t)ptr - h->base;

        size_t idx = offset / block_sz;
        h->bitmap[idx >> 6] ^= (1ULL << (idx & 63));

        if ((h->bitmap[idx >> 6] & (1ULL << (idx & 63)))) {   /* buddy still in use — track for later */
            uintptr_t buddy_off = offset ^ block_sz;
            void *buddy_blk = (void *)(h->base + buddy_off);

            /* Remove buddy from its freelist */
            void **pp = &h->freelist[order];
            while (*pp && *pp != buddy_blk)
                pp = (void **)*pp;
            if (*pp == buddy_blk) {
                *pp = *(void **)buddy_blk;
                if (offset < buddy_off) ptr = buddy_blk;  /* merge into higher-addressed half */
                order++;
                continue;
            }
        }
        break;
    }

    *(void **)ptr = h->freelist[order];
    h->freelist[order] = ptr;
    h->free_bytes += block_size_for_order(h, order + 1);   /* account for coalesced block */

    pthread_mutex_unlock(&h->lock);
}

size_t buddy_free_bytes(buddy_heap_t *h)
{
    pthread_mutex_lock(&h->lock);
    size_t n = h->free_bytes;
    pthread_mutex_unlock(&h->lock);
    return n;
}

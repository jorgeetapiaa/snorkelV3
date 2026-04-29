#include "pool.h"
#include "buddy.h"
#include "coalesce.h"
#include "tier.h"

#include <stdlib.h>
#include <string.h>

static int tier_setup(pool_tier_t* tier, int base, int num_slots)
{
    int level;
    int max_level;

    tier->base       = base;
    tier->num_slots  = num_slots;
    tier->arena      = (uint8_t*) malloc((size_t)num_slots * POOL_SLOT_BYTES);
    if (!tier->arena) return -1;

    tier->block_meta = (pool_block_t*) calloc((size_t)num_slots, sizeof(pool_block_t));
    if (!tier->block_meta) { free(tier->arena); tier->arena = NULL; return -1; }

    for (level = 0; level <= POOL_MAX_LEVEL; ++level)
        tier->free_lists[level] = NULL;

    /* Determine the highest level for this tier (largest power of two
     * <= num_slots).  Push one top-level block representing the whole
     * arena. */
    max_level = 0;
    while ((1 << (max_level + 1)) <= num_slots) ++max_level;
    tier->max_level = max_level;
    tier_push_free(tier, base, max_level);
    return 0;
}

int pool_init(pool_t* pool)
{
    if (tier_setup(&pool->tier[POOL_TIER_HOT],
                   POOL_TIER_BASE_HOT,  POOL_TIER_SLOTS_HOT)  != 0) return -1;
    if (tier_setup(&pool->tier[POOL_TIER_WARM],
                   POOL_TIER_BASE_WARM, POOL_TIER_SLOTS_WARM) != 0) return -1;
    if (tier_setup(&pool->tier[POOL_TIER_COLD],
                   POOL_TIER_BASE_COLD, POOL_TIER_SLOTS_COLD) != 0) return -1;
    return 0;
}

void pool_destroy(pool_t* pool)
{
    int t;
    for (t = 0; t < POOL_NUM_TIERS; ++t) {
        free(pool->tier[t].arena);
        free(pool->tier[t].block_meta);
        pool->tier[t].arena = NULL;
        pool->tier[t].block_meta = NULL;
    }
}

static void* slot_addr(const pool_tier_t* tier, int block_index)
{
    int intra = block_index - tier->base;
    return tier->arena + (size_t)intra * POOL_SLOT_BYTES;
}

/* Recursive allocate: split larger blocks down to the requested level. */
static pool_block_t* tier_alloc_level(pool_tier_t* tier, int level)
{
    pool_block_t* b;
    int sibling_intra;
    int parent_intra;

    if (level > tier->max_level) return NULL;

    b = tier_pop_free(tier, level);
    if (b) return b;

    /* No free block at this level; split a larger block. */
    pool_block_t* big = tier_alloc_level(tier, level + 1);
    if (!big) return NULL;

    /* Split big into two siblings at `level`. */
    parent_intra = big->index - tier->base;
    sibling_intra = parent_intra | (1 << level);
    /* Push the upper half onto the free list at `level`. */
    tier_push_free(tier, sibling_intra + tier->base, level);
    /* Reuse `big`'s metadata to represent the lower-half allocated block. */
    big->level = level;
    return big;
}

void* pool_alloc(pool_t* pool, int tier_id, int level)
{
    pool_tier_t* tier;
    pool_block_t* b;

    if (tier_id < 0 || tier_id >= POOL_NUM_TIERS) return NULL;
    tier = &pool->tier[tier_id];
    b = tier_alloc_level(tier, level);
    if (!b) return NULL;
    return slot_addr(tier, b->index);
}

static int index_from_addr(const pool_tier_t* tier, void* ptr)
{
    size_t offset = (size_t)((uint8_t*)ptr - tier->arena);
    return (int)(offset / POOL_SLOT_BYTES) + tier->base;
}

void pool_free(pool_t* pool, int tier_id, void* ptr)
{
    pool_tier_t* tier;
    int block_index;
    int level = 0;

    if (!ptr || tier_id < 0 || tier_id >= POOL_NUM_TIERS) return;
    tier = &pool->tier[tier_id];
    block_index = index_from_addr(tier, ptr);

    /* Walk upward, merging with buddy at each level whenever possible. */
    while (level < tier->max_level) {
        int sibling = buddy_sibling(tier, block_index, level);
        if (!tier_is_free(tier, sibling, level)) break;
        tier_remove_free(tier, sibling, level);
        block_index = coalesce_up(tier, block_index, level);
        level++;
    }
    tier_push_free(tier, block_index, level);
}

void* alloc_hot(pool_t* pool)
{
    return pool_alloc(pool, POOL_TIER_HOT, 0);
}

void free_hot(pool_t* pool, void* ptr)
{
    pool_free(pool, POOL_TIER_HOT, ptr);
}

int pool_free_count(const pool_tier_t* tier, int level)
{
    int n = 0;
    const pool_block_t* cur = tier->free_lists[level];
    while (cur) { ++n; cur = cur->next_free; }
    return n;
}

int pool_total_free_slots(const pool_tier_t* tier)
{
    int level, total = 0;
    for (level = 0; level <= tier->max_level; ++level)
        total += pool_free_count(tier, level) * (1 << level);
    return total;
}

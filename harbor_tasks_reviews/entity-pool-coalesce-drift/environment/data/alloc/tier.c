#include "pool.h"
#include "buddy.h"

#include <stdlib.h>
#include <string.h>

/* Helpers operating on a single tier's free lists. */

static pool_block_t* meta_for(pool_tier_t* tier, int block_index)
{
    int intra = block_index - tier->base;
    return &tier->block_meta[intra];
}

void tier_push_free(pool_tier_t* tier, int block_index, int level)
{
    pool_block_t* b = meta_for(tier, block_index);
    b->index = block_index;
    b->level = level;
    b->next_free = tier->free_lists[level];
    tier->free_lists[level] = b;
}

pool_block_t* tier_pop_free(pool_tier_t* tier, int level)
{
    pool_block_t* b = tier->free_lists[level];
    if (b) tier->free_lists[level] = b->next_free;
    return b;
}

int tier_remove_free(pool_tier_t* tier, int block_index, int level)
{
    pool_block_t** cur = &tier->free_lists[level];
    while (*cur) {
        if ((*cur)->index == block_index) {
            *cur = (*cur)->next_free;
            return 1;
        }
        cur = &(*cur)->next_free;
    }
    return 0;
}

int tier_is_free(const pool_tier_t* tier, int block_index, int level)
{
    const pool_block_t* cur = tier->free_lists[level];
    while (cur) {
        if (cur->index == block_index) return 1;
        cur = cur->next_free;
    }
    return 0;
}

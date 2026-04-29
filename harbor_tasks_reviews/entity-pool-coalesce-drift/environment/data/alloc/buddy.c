#include "buddy.h"

int buddy_intra(const pool_tier_t* tier, int block_index)
{
    return block_index - tier->base;
}

int buddy_sibling(const pool_tier_t* tier, int block_index, int level)
{
    int i = buddy_intra(tier, block_index);
    return (i ^ (1 << level)) + tier->base;
}

int buddy_level_size(int level)
{
    return 1 << level;
}

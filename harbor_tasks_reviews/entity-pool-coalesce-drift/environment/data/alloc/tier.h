#ifndef TIER_H
#define TIER_H

#include "pool.h"

void          tier_push_free(pool_tier_t* tier, int block_index, int level);
pool_block_t* tier_pop_free (pool_tier_t* tier, int level);
int           tier_remove_free(pool_tier_t* tier, int block_index, int level);
int           tier_is_free  (const pool_tier_t* tier, int block_index, int level);

#endif /* TIER_H */

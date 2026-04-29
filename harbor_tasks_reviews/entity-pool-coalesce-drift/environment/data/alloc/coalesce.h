#ifndef COALESCE_H
#define COALESCE_H

#include "pool.h"

/* Compute the parent block index for a freshly freed block at the given
 * level inside its tier.  Returns the parent index in tier-base-offset
 * coordinates.  Caller has already verified that the buddy at the same
 * level is free so the block is eligible to merge upward. */
int coalesce_up(const pool_tier_t* tier, int block_index, int level);

#endif /* COALESCE_H */

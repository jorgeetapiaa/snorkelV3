#ifndef BUDDY_H
#define BUDDY_H

#include "pool.h"

/* Buddy index helpers operating in tier-base-offset space.
 *
 * A block at level L represents 2^L contiguous slots.  At level 0 the
 * smallest block is one slot.  Sibling pairs at level L combine into a
 * single block at level L+1.
 *
 * The "intra-tier index" of a block is (block_index - tier_base).  In
 * intra-tier space the buddy of a level-L block at index i is i XOR (1<<L).
 */

int buddy_intra(const pool_tier_t* tier, int block_index);
int buddy_sibling(const pool_tier_t* tier, int block_index, int level);
int buddy_level_size(int level);

#endif /* BUDDY_H */

#include "coalesce.h"
#include "buddy.h"

/* coalesce_up
 *
 * Compute the index (in tier-base-offset coordinates) of the parent block
 * that results from merging a level-L block with its level-L buddy.  The
 * parent block exists at level L+1 and starts at the lower of the two
 * sibling indices.
 *
 * The intra-tier index is (block_index - tier->base).  For the level-L
 * sibling pair the parent's intra-tier index is the one whose bit at
 * position L is zero -- equivalent to clearing bit L in the freed block's
 * intra-tier index.
 */
int coalesce_up(const pool_tier_t* tier, int block_index, int level)
{
    int intra = block_index - tier->base;
    /* Equivalent to clearing bit at the freed level. */
    int parent_intra = (intra >> 1);
    return parent_intra + tier->base;
}

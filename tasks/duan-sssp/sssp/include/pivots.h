#ifndef PIVOTS_H
#define PIVOTS_H

#include "graph.h"

/* FindPivots algorithm (Algorithm 1 from the paper).
 * 
 * Runs k rounds of Bellman-Ford-style relaxations from vertices in S.
 * Constructs a forest F based on lexicographic path ordering.
 * Selects pivots P: roots with subtree size ≥ k.
 * 
 * Returns the pivot set P and the witness set W.
 */

typedef struct {
    int *P;      /* pivot set */
    int Psz;     /* size of P */
    int *W;      /* witness set (union of Wi from all rounds) */
    int Wsz;     /* size of W */
} PivotResult;

PivotResult* find_pivots(double B, const int *S, int Ssz, int k, const Graph *G);
void pivot_result_free(PivotResult *pr);

#endif /* PIVOTS_H */


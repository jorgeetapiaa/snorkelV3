#ifndef BMSSP_H
#define BMSSP_H

#include "graph.h"

/* BMSSP: Bounded Multi-Source Shortest Paths (Algorithm 3 from the paper).
 * 
 * Recursively computes shortest paths from source set S with boundary B.
 * Uses the partial-sorting data structure and pivot-finding.
 * 
 * Parameters:
 *   l: recursion level
 *   B: boundary distance
 *   S: source set
 *   Ssz: size of S
 *   G: the graph
 *   k: parameter k = floor(log^{1/3} n)
 *   t: parameter t = floor(log^{2/3} n)
 * 
 * Returns:
 *   B_out: final boundary
 *   U_out: completed vertex set
 *   U_size_out: size of U
 */
void BMSSP(int l, double B, const int *S, int Ssz,
           const Graph *G, int k, int t,
           double *B_out, int **U_out, int *U_size_out);

/* Base case: mini-Dijkstra (Algorithm 2 from the paper).
 * Extracts at most k+1 vertices from the frontier.
 */
void base_case(double B, const int *S, int Ssz,
               const Graph *G, int k,
               double *B_out, int **U_out, int *U_size_out);

#endif /* BMSSP_H */


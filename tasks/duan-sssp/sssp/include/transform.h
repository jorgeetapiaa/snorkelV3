#ifndef TRANSFORM_H
#define TRANSFORM_H

#include "graph.h"

/* Constant-degree transformation as described in the paper.
 * Transforms any directed graph to one with max in-degree and out-degree ≤ 2.
 * 
 * Each vertex v is replaced by a cycle of deg(v) nodes connected by zero-weight edges.
 * For each original edge (u → v, w), we create edge (x_uv → x_vu, w).
 */

typedef struct {
    Graph *transformed;
    int *original_to_first;  /* maps original vertex to first node in cycle */
    int *node_to_original;   /* maps transformed node to original vertex */
    int original_n;
    int transformed_n;
} TransformResult;

TransformResult* transform_to_constant_degree(const Graph *G);
void transform_free(TransformResult *tr);

/* Map distances back from transformed graph to original */
void map_distances_back(const TransformResult *tr, double *dhat_transformed, double *dhat_original);

#endif /* TRANSFORM_H */


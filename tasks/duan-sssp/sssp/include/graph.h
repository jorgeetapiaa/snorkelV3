#ifndef GRAPH_H
#define GRAPH_H

#include <stddef.h>

/* Edge representation */
typedef struct Edge {
    int to;
    double weight;
    struct Edge *next;
} Edge;

/* Graph representation using adjacency lists */
typedef struct Graph {
    int n;           /* number of vertices */
    int m;           /* number of edges */
    Edge **adj;      /* adjacency list for each vertex */
    int *in_degree;  /* in-degree of each vertex */
    int *out_degree; /* out-degree of each vertex */
} Graph;

/* Global distance estimates and predecessor information */
extern double *dhat;        /* distance estimates */
extern int *Pred;           /* predecessor array */
extern int *DepthAlpha;     /* depth in path for lexicographic ordering */

/* Graph construction and manipulation */
Graph* graph_create(int n);
void graph_add_edge(Graph *G, int from, int to, double weight);
void graph_free(Graph *G);
Graph* graph_copy(const Graph *G);

/* Initialize global arrays */
void init_distance_arrays(int n, int source);
void free_distance_arrays(void);

#endif /* GRAPH_H */


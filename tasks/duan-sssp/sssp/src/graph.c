#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "graph.h"

/* Global arrays */
double *dhat = NULL;
int *Pred = NULL;
int *DepthAlpha = NULL;

Graph* graph_create(int n) {
    Graph *G = (Graph*)malloc(sizeof(Graph));
    if (!G) {
        fprintf(stderr, "Failed to allocate graph\n");
        exit(1);
    }
    
    G->n = n;
    G->m = 0;
    G->adj = (Edge**)calloc(n, sizeof(Edge*));
    G->in_degree = (int*)calloc(n, sizeof(int));
    G->out_degree = (int*)calloc(n, sizeof(int));
    
    if (!G->adj || !G->in_degree || !G->out_degree) {
        fprintf(stderr, "Failed to allocate graph arrays\n");
        exit(1);
    }
    
    return G;
}

void graph_add_edge(Graph *G, int from, int to, double weight) {
    Edge *e = (Edge*)malloc(sizeof(Edge));
    if (!e) {
        fprintf(stderr, "Failed to allocate edge\n");
        exit(1);
    }
    
    e->to = to;
    e->weight = weight;
    e->next = G->adj[from];
    G->adj[from] = e;
    
    G->out_degree[from]++;
    G->in_degree[to]++;
    G->m++;
}

void graph_free(Graph *G) {
    if (!G) return;
    
    for (int i = 0; i < G->n; i++) {
        Edge *e = G->adj[i];
        while (e) {
            Edge *next = e->next;
            free(e);
            e = next;
        }
    }
    
    free(G->adj);
    free(G->in_degree);
    free(G->out_degree);
    free(G);
}

Graph* graph_copy(const Graph *G) {
    Graph *copy = graph_create(G->n);
    
    for (int u = 0; u < G->n; u++) {
        Edge *e = G->adj[u];
        while (e) {
            graph_add_edge(copy, u, e->to, e->weight);
            e = e->next;
        }
    }
    
    return copy;
}

void init_distance_arrays(int n, int source) {
    dhat = (double*)malloc(n * sizeof(double));
    Pred = (int*)malloc(n * sizeof(int));
    DepthAlpha = (int*)malloc(n * sizeof(int));
    
    if (!dhat || !Pred || !DepthAlpha) {
        fprintf(stderr, "Failed to allocate distance arrays\n");
        exit(1);
    }
    
    for (int i = 0; i < n; i++) {
        dhat[i] = INFINITY;
        Pred[i] = -1;
        DepthAlpha[i] = 0;
    }
    
    dhat[source] = 0.0;
    Pred[source] = source;
    DepthAlpha[source] = 0;
}

void free_distance_arrays(void) {
    free(dhat);
    free(Pred);
    free(DepthAlpha);
    dhat = NULL;
    Pred = NULL;
    DepthAlpha = NULL;
}


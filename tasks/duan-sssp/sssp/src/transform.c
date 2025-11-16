#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "transform.h"

/* Constant-degree transformation.
 * 
 * For each vertex v with degree d(v), create a cycle of d(v) nodes.
 * Each original edge (u → v) gets a corresponding "slot" in u's cycle and v's cycle.
 * Connect slot_u → slot_v with the original edge weight.
 * Connect consecutive slots in each cycle with zero weight.
 */

TransformResult* transform_to_constant_degree(const Graph *G) {
    TransformResult *tr = (TransformResult*)malloc(sizeof(TransformResult));
    if (!tr) {
        fprintf(stderr, "Failed to allocate transform result\n");
        exit(1);
    }
    
    tr->original_n = G->n;
    
    /* Calculate total number of nodes in transformed graph */
    int total_nodes = 0;
    for (int v = 0; v < G->n; v++) {
        int degree = G->in_degree[v] + G->out_degree[v];
        if (degree == 0) degree = 1; /* isolated vertex gets 1 node */
        total_nodes += degree;
    }
    
    tr->transformed_n = total_nodes;
    tr->transformed = graph_create(total_nodes);
    tr->original_to_first = (int*)malloc(G->n * sizeof(int));
    tr->node_to_original = (int*)malloc(total_nodes * sizeof(int));
    
    if (!tr->original_to_first || !tr->node_to_original) {
        fprintf(stderr, "Failed to allocate transform arrays\n");
        exit(1);
    }
    
    /* Assign nodes to each original vertex */
    int node_counter = 0;
    int *cycle_size = (int*)calloc(G->n, sizeof(int));
    
    for (int v = 0; v < G->n; v++) {
        int degree = G->in_degree[v] + G->out_degree[v];
        if (degree == 0) degree = 1;
        
        tr->original_to_first[v] = node_counter;
        cycle_size[v] = degree;
        
        for (int i = 0; i < degree; i++) {
            tr->node_to_original[node_counter + i] = v;
        }
        
        node_counter += degree;
    }
    
    /* Create cycle edges (zero weight) */
    for (int v = 0; v < G->n; v++) {
        int first = tr->original_to_first[v];
        int size = cycle_size[v];
        
        for (int i = 0; i < size; i++) {
            int next = (i + 1) % size;
            graph_add_edge(tr->transformed, first + i, first + next, 0.0);
        }
    }
    
    /* Assign slots for edges.
     * For each vertex, we'll use first half of cycle for incoming edges,
     * second half for outgoing edges.
     */
    int *in_slot = (int*)calloc(G->n, sizeof(int));
    int *out_slot = (int*)calloc(G->n, sizeof(int));
    
    for (int v = 0; v < G->n; v++) {
        out_slot[v] = 0;
        in_slot[v] = G->out_degree[v];
    }
    
    /* Add transformed edges */
    for (int u = 0; u < G->n; u++) {
        Edge *e = G->adj[u];
        while (e) {
            int v = e->to;
            double w = e->weight;
            
            /* Get slot in u's cycle for this outgoing edge */
            int u_slot = tr->original_to_first[u] + out_slot[u];
            out_slot[u]++;
            
            /* Get slot in v's cycle for this incoming edge */
            int v_slot = tr->original_to_first[v] + in_slot[v];
            in_slot[v]++;
            
            /* Add edge from u_slot to v_slot */
            graph_add_edge(tr->transformed, u_slot, v_slot, w);
            
            e = e->next;
        }
    }
    
    free(cycle_size);
    free(in_slot);
    free(out_slot);
    
    return tr;
}

void transform_free(TransformResult *tr) {
    if (!tr) return;
    graph_free(tr->transformed);
    free(tr->original_to_first);
    free(tr->node_to_original);
    free(tr);
}

void map_distances_back(const TransformResult *tr, double *dhat_transformed, double *dhat_original) {
    /* For each original vertex, take minimum distance of all nodes in its cycle */
    for (int v = 0; v < tr->original_n; v++) {
        dhat_original[v] = INFINITY;
    }
    
    for (int node = 0; node < tr->transformed_n; node++) {
        int orig = tr->node_to_original[node];
        if (dhat_transformed[node] < dhat_original[orig]) {
            dhat_original[orig] = dhat_transformed[node];
        }
    }
}


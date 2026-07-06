'use strict';
// Reference solution for the coil directed-graph node-labeling inference task.
//
// Every label is an input-only function of the graph's structure. Compute the strongly-
// connected components (SCCs). A node is "cyclic" if its SCC has size >= 2 (it sits on a
// directed cycle). For each node, fwdEcc is the greatest shortest-path distance (in edges)
// from it to any node it can reach, and bwdEcc is the greatest shortest-path distance from
// any node that can reach it, in to it. Then:
//   cyclic (SCC size >= 2)   -> the size of its SCC
//   source (in-degree 0)     -> its forward eccentricity (fwdEcc)
//   other  (in-degree >= 1)  -> its backward eccentricity (bwdEcc)
//   clamp to 1..9.

function label(graph) {
  const n = graph.n;
  const out = Array.from({ length: n }, () => []);
  const inn = Array.from({ length: n }, () => []);
  const inDeg = new Array(n).fill(0);
  for (const [u, v] of graph.edges) { out[u].push(v); inn[v].push(u); inDeg[v]++; }

  // Tarjan SCC (iterative)
  const idx = new Array(n).fill(-1), low = new Array(n).fill(0), onStk = new Array(n).fill(false);
  const comp = new Array(n).fill(-1);
  const stk = [];
  let counter = 0, nComp = 0;
  for (let s = 0; s < n; s++) {
    if (idx[s] !== -1) continue;
    const work = [[s, 0]];
    while (work.length) {
      const top = work[work.length - 1];
      const u = top[0];
      if (top[1] === 0) { idx[u] = low[u] = counter++; stk.push(u); onStk[u] = true; }
      let recursed = false;
      while (top[1] < out[u].length) {
        const v = out[u][top[1]++];
        if (idx[v] === -1) { work.push([v, 0]); recursed = true; break; }
        else if (onStk[v]) low[u] = Math.min(low[u], idx[v]);
      }
      if (recursed) continue;
      if (low[u] === idx[u]) { while (true) { const w = stk.pop(); onStk[w] = false; comp[w] = nComp; if (w === u) break; } nComp++; }
      work.pop();
      if (work.length) { const pnode = work[work.length - 1][0]; low[pnode] = Math.min(low[pnode], low[u]); }
    }
  }
  const sccCount = new Array(nComp).fill(0);
  for (let i = 0; i < n; i++) sccCount[comp[i]]++;

  const ecc = (start, adj) => {
    const dist = new Array(n).fill(-1); dist[start] = 0; const q = [start]; let far = 0;
    while (q.length) { const u = q.shift(); if (dist[u] > far) far = dist[u]; for (const v of adj[u]) if (dist[v] === -1) { dist[v] = dist[u] + 1; q.push(v); } }
    return far;
  };

  const res = new Array(n);
  for (let i = 0; i < n; i++) {
    let base;
    if (sccCount[comp[i]] >= 2) base = sccCount[comp[i]];
    else if (inDeg[i] === 0) base = ecc(i, out);
    else base = ecc(i, inn);
    res[i] = Math.max(1, Math.min(base, 9));
  }
  return res;
}

module.exports = { label };

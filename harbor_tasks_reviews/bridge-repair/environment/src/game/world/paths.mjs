export function shortestPath(world, from, to) {
  if (from === to) return [];
  const queue = [from];
  const prev = new Map([[from, null]]);
  let head = 0;
  while (head < queue.length) {
    const current = queue[head];
    head += 1;
    for (const edge of world.adjacency.get(current) ?? []) {
      if (prev.has(edge.to)) continue;
      prev.set(edge.to, current);
      if (edge.to === to) {
        const path = [to];
        let walk = current;
        while (walk && walk !== from) {
          path.push(walk);
          walk = prev.get(walk);
        }
        path.reverse();
        return path;
      }
      queue.push(edge.to);
    }
  }
  return [];
}

export function travelTurns(world, from, to) {
  const edge = (world.adjacency.get(from) ?? []).find((entry) => entry.to === to);
  return edge ? edge.turns : null;
}

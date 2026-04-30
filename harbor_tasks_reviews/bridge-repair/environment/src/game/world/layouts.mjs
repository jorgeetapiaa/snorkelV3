export function makeRiverNodes(cfg) {
  const nodes = [{ id: "depot", name: "Maintenance Depot", kind: "depot", mile: 0 }];
  for (let i = 1; i <= cfg.bridgeCount; i += 1) {
    nodes.push({
      id: `b${String(i).padStart(2, "0")}`,
      name: `Bridge Dock ${i}`,
      kind: "bridge",
      mile: i * 3 + (i % 3),
    });
  }
  return nodes;
}

export function makeRiverEdges(nodes, cfg) {
  const edges = [];
  for (let i = 0; i < nodes.length - 1; i += 1) {
    edges.push({
      from: nodes[i].id,
      to: nodes[i + 1].id,
      turns: i % 4 === 0 && cfg.level >= 2 ? 2 : 1,
    });
  }
  if (cfg.level >= 2) {
    for (let i = 2; i < nodes.length - 2; i += 4) {
      edges.push({ from: nodes[i].id, to: nodes[i + 2].id, turns: 2 });
    }
  }
  if (cfg.level >= 3) {
    for (let i = 3; i < nodes.length - 3; i += 5) {
      edges.push({ from: nodes[i].id, to: nodes[i + 3].id, turns: 3 });
    }
  }
  return edges;
}

import { BRIDGE_NAMES, REGION_NAMES } from "./riverNames.mjs";
import { makeRiverEdges, makeRiverNodes } from "./layouts.mjs";

export function buildRiver(cfg) {
  const nodes = makeRiverNodes(cfg);
  const edges = makeRiverEdges(nodes, cfg);
  const adjacency = new Map(nodes.map((node) => [node.id, []]));
  for (const edge of edges) {
    adjacency.get(edge.from).push({ to: edge.to, turns: edge.turns });
    adjacency.get(edge.to).push({ to: edge.from, turns: edge.turns });
  }
  const regions = Array.from({ length: cfg.regionCount }, (_, index) => ({
    id: `r${index + 1}`,
    name: REGION_NAMES[index],
  }));
  const bridgeNodes = nodes.filter((node) => node.kind === "bridge");
  const bridges = bridgeNodes.map((node, index) => ({
    id: `bridge_${String(index + 1).padStart(2, "0")}`,
    node_id: node.id,
    name: BRIDGE_NAMES[index],
    region_id: regions[index % regions.length].id,
  }));
  return { nodes, edges, adjacency, regions, bridges };
}

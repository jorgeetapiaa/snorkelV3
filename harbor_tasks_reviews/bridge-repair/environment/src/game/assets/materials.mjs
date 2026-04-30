export function createMaterials(cfg) {
  return Array.from({ length: cfg.materialCount }, (_, index) => ({
    id: `material_${String(index + 1).padStart(2, "0")}`,
    type: "material",
    location: { kind: "node", node_id: "depot" },
    consumed: false,
  }));
}

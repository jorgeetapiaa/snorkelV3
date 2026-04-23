export function groveInfluence(tree, groves) {
  let score = 0;
  for (const grove of groves) {
    const dx = tree.x - grove.x;
    const dy = tree.y - grove.y;
    const dist2 = dx * dx + dy * dy;
    const influence = Math.exp(-dist2 / grove.radius2) * grove.weight;
    score += influence;
  }
  return score;
}

export function gradeFromScore(score) {
  if (score >= 0.78) return "HIGH";
  if (score >= 0.24) return "MEDIUM";
  return "LOW";
}

function clampScore(score) {
  return Math.max(0, Math.min(100, Math.round(score)));
}

function priorityFromScore(score) {
  if (score >= 75) return 'emergency';
  if (score >= 55) return 'high';
  if (score >= 30) return 'medium';
  return 'routine';
}

module.exports = { clampScore, priorityFromScore };

function compareCats(a, b) {
  if (a.power !== b.power) return b.power - a.power;
  return b.priority - a.priority;
}

export function resolveCollisions(intentions, livingCats) {
  const groupByCell = new Map();
  for (const cat of livingCats) {
    const intent = intentions.get(cat.id);
    if (!intent) continue;
    const target = intent.targetPosition || cat.position;
    const key = `${target[0]},${target[1]}`;
    if (!groupByCell.has(key)) groupByCell.set(key, []);
    groupByCell.get(key).push(cat);
  }

  const deaths = [];
  for (const [, group] of groupByCell) {
    if (group.length < 2) continue;
    const sorted = [...group].sort(compareCats);
    const winner = sorted[0];
    for (let i = 1; i < sorted.length; i += 1) {
      const loser = sorted[i];
      deaths.push({ cat_id: loser.id, killer_id: winner.id, position: [...loser.position] });
      loser.state = "dead";
      loser.power = 0;
      loser.dead = true;
    }
  }
  return deaths;
}

export function buildGroves(rng, config, camp) {
  const groves = [];
  for (let i = 0; i < config.groveCount; i += 1) {
    const high = i < Math.ceil(config.groveCount * 0.45);
    let x = rng.int(1, config.width - 2);
    let y = rng.int(1, config.height - 2);
    if (Math.abs(x - camp.x) + Math.abs(y - camp.y) < 3) {
      x = Math.max(1, Math.min(config.width - 2, x + (x <= camp.x ? -2 : 2)));
      y = Math.max(1, Math.min(config.height - 2, y + (y <= camp.y ? -2 : 2)));
    }
    groves.push({
      x,
      y,
      radius2: rng.int(9, 22),
      weight: high ? rng.float() * 0.65 + 0.85 : -(rng.float() * 0.5 + 0.2),
    });
  }
  return groves;
}

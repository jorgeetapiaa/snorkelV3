import { applyImpact, blocksFloat } from "./collision.mjs";

export function moveFloats(game) {
  for (const float of game.floats) {
    const dx = Math.sign(float.vx);
    const dy = Math.sign(float.vy);
    const steps = Math.max(Math.abs(float.vx), Math.abs(float.vy));
    if (steps === 0) continue;
    let moved = 0;
    let impacted = false;
    for (let i = 0; i < steps; i += 1) {
      const nx = float.x + dx;
      const ny = float.y + dy;
      if (blocksFloat(game, float, nx, ny)) {
        impacted = true;
        break;
      }
      float.x = nx;
      float.y = ny;
      moved += 1;
    }
    if (impacted) applyImpact(float, steps);
    game.ledger.float_steps += moved;
  }
}

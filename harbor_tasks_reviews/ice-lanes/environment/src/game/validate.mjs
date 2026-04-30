export function assertActive(game) {
  if (game.status !== "running") throw new Error("Game is already complete");
}

export function normalizeMoves(body, actionLimit) {
  const moves = Array.isArray(body?.moves) ? body.moves.slice(0, actionLimit) : [];
  return moves
    .map((move) => ({
      from: typeof move?.from === "string" ? move.from : null,
      to: typeof move?.to === "string" ? move.to : null,
      count: Number.isInteger(move?.count) ? move.count : Number.parseInt(move?.count || "0", 10),
    }))
    .filter((move) => move.from && move.to && Number.isInteger(move.count) && move.count > 0);
}

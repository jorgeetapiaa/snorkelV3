import { currentGuestScore } from "../guests/satisfaction.mjs";

export function recomputeScore(game) {
  if (game.guests.length === 0) {
    game.score = 0;
    return game.score;
  }
  const total = game.guests.reduce(
    (sum, guest) => sum + (guest.status === "exited" ? guest.finalScore : currentGuestScore(guest)),
    0,
  );
  game.score = Math.round((total / game.guests.length) * 100);
  return game.score;
}

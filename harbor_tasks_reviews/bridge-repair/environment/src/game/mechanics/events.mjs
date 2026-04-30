export function addReport(game, event) {
  game.recentReports.push({ turn: game.turn, ...event });
  if (game.recentReports.length > 40) {
    game.recentReports.splice(0, game.recentReports.length - 40);
  }
}

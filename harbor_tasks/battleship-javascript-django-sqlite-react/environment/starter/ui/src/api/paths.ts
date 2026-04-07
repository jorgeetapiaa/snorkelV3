/**
 * REST paths aligned with the Django API under /app/server.py.
 * (React board cells: "." water, "O" miss, "X" hit — see src/constants.ts.)
 */

export function registerPath(): string {
  return "/register";
}

export function gamesCollectionPath(): string {
  return "/games";
}

export function gameDetailPath(gameId: string): string {
  return `/games/${encodeURIComponent(gameId)}`;
}

export function gameJoinPath(gameId: string): string {
  return `/games/${encodeURIComponent(gameId)}/join`;
}

export function gamePlacePath(gameId: string): string {
  return `/games/${encodeURIComponent(gameId)}/place`;
}

export function gameShotsPath(gameId: string): string {
  return `/games/${encodeURIComponent(gameId)}/shots`;
}

export function gameHistoryPath(gameId: string): string {
  return `/games/${encodeURIComponent(gameId)}/history`;
}

export function scoresPath(): string {
  return "/scores";
}

export function healthPath(): string {
  return "/health";
}

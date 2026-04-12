"use strict";

function healthPath() {
  return "/health";
}

function gamesPath() {
  return "/games";
}

function gamePath(gameId) {
  return `/games/${encodeURIComponent(gameId)}`;
}

function guessesPath(gameId) {
  return `/games/${encodeURIComponent(gameId)}/guesses`;
}

module.exports = { healthPath, gamesPath, gamePath, guessesPath };

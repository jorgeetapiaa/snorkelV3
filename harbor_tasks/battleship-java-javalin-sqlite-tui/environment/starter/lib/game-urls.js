"use strict";

function registerPath() {
  return "/register";
}

function gamesCollectionPath() {
  return "/games";
}

function gameDetailPath(gameId) {
  return `/games/${encodeURIComponent(gameId)}`;
}

function gameJoinPath(gameId) {
  return `/games/${encodeURIComponent(gameId)}/join`;
}

function gamePlacePath(gameId) {
  return `/games/${encodeURIComponent(gameId)}/place`;
}

function gameShotsPath(gameId) {
  return `/games/${encodeURIComponent(gameId)}/shots`;
}

function gameHistoryPath(gameId) {
  return `/games/${encodeURIComponent(gameId)}/history`;
}

function scoresPath() {
  return "/scores";
}

function healthPath() {
  return "/health";
}

module.exports = {
  registerPath,
  gamesCollectionPath,
  gameDetailPath,
  gameJoinPath,
  gamePlacePath,
  gameShotsPath,
  gameHistoryPath,
  scoresPath,
  healthPath,
};

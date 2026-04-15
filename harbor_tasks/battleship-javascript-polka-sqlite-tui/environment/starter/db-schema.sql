CREATE TABLE IF NOT EXISTS players (
    id TEXT PRIMARY KEY,
    name TEXT
);

CREATE TABLE IF NOT EXISTS games (
    id TEXT PRIMARY KEY,
    player1_id TEXT,
    player2_id TEXT,
    state TEXT NOT NULL DEFAULT 'waiting'
);

CREATE TABLE IF NOT EXISTS shots (
    game_id TEXT NOT NULL,
    shooter_id TEXT NOT NULL,
    row INTEGER NOT NULL,
    col INTEGER NOT NULL,
    result TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scores (
    player_id TEXT PRIMARY KEY,
    wins INTEGER NOT NULL DEFAULT 0,
    total_games INTEGER NOT NULL DEFAULT 0
);

import fs from "node:fs";
import Database from "better-sqlite3";
import type { GameState } from "./types.js";

const DB_PATH = "/app/data/games.db";

let db: Database.Database | null = null;

export function initDb(): Database.Database {
  if (db) {
    return db;
  }
  fs.mkdirSync("/app/data", { recursive: true });
  db = new Database(DB_PATH);
  db.exec(`
    CREATE TABLE IF NOT EXISTS games (
      id TEXT PRIMARY KEY,
      state TEXT NOT NULL
    );
  `);
  return db;
}

export function createGameRecord(gameId: string): void {
  const conn = initDb();
  conn
    .prepare("INSERT OR REPLACE INTO games (id, state) VALUES (?, ?)")
    .run(gameId, "active");
}

export function updateGameState(gameId: string, state: GameState): void {
  const conn = initDb();
  conn.prepare("UPDATE games SET state = ? WHERE id = ?").run(state, gameId);
}

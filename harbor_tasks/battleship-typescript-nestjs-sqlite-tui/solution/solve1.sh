#!/usr/bin/env bash
# Milestone 1: Game engine, SQLite persistence, NestJS API (TypeScript).

set -euo pipefail
mkdir -p /app /app/data /app/output

cat > /app/tsconfig.json << 'TSCONFIG'
{
  "compilerOptions": {
    "module": "commonjs",
    "target": "ES2022",
    "experimentalDecorators": true,
    "emitDecoratorMetadata": true,
    "esModuleInterop": true,
    "strict": false,
    "outDir": "./dist",
    "rootDir": "."
  },
  "include": ["./**/*.ts"],
  "exclude": ["node_modules", "dist"]
}
TSCONFIG

cat > /app/game_engine.ts << 'ENGINE'
const SIZE = 10;
const FLEET = [5, 4, 3, 3, 2];
const games: Record<string, any> = {};

let _idCounter = 0;
function _randomId(): string {
  _idCounter++;
  return "g_" + Date.now() + "_" + _idCounter + "_" + Math.random().toString(36).slice(2, 11);
}

export function create_game(): { id: string } {
  const gameId = _randomId();
  games[gameId] = {
    id: gameId,
    boards: {} as Record<string, number[][]>,
    ships: {} as Record<string, number[][][]>,
    sides: [] as string[],
    currentTurn: null as string | null,
    shots: [] as any[],
    gameOver: false,
    winner: null as string | null,
  };
  return { id: gameId };
}

export function getGame(gameId: string): any {
  if (!games[gameId]) throw new Error("Game not found");
  return games[gameId];
}

function _cells(row: number, col: number, length: number, orientation: string): number[][] {
  const out: number[][] = [];
  for (let i = 0; i < length; i++) {
    if (orientation === "horizontal") {
      out.push([row, col + i]);
    } else {
      out.push([row + i, col]);
    }
  }
  return out;
}

function _inBounds(row: number, col: number): boolean {
  return row >= 0 && row < SIZE && col >= 0 && col < SIZE;
}

export function place_ships(gameId: string, playerId: string, placements: any[]): void {
  const game = getGame(gameId);
  if (!Array.isArray(placements) || placements.length !== FLEET.length) {
    throw new Error("Invalid fleet");
  }
  const expectedLens = [...FLEET].sort((a, b) => b - a);
  const gotLens = placements.map((p) => p.length).sort((a, b) => b - a);
  if (gotLens.length !== expectedLens.length || gotLens.some((v, i) => v !== expectedLens[i])) {
    throw new Error("Invalid fleet lengths");
  }
  const board: number[][] = Array.from({ length: SIZE }, () => new Array(SIZE).fill(0));
  const ships: number[][][] = [];

  for (let idx = 0; idx < placements.length; idx++) {
    const p = placements[idx];
    const row: number = p.row;
    const col: number = p.col;
    const length: number = p.length;
    const orientation: string = p.orientation || "horizontal";
    if (orientation !== "horizontal" && orientation !== "vertical") {
      throw new Error("Invalid orientation");
    }
    const cells = _cells(row, col, length, orientation);
    for (const [r, c] of cells) {
      if (!_inBounds(r, c)) throw new Error("Out of bounds");
      if (board[r][c] !== 0) throw new Error("Overlap");
      board[r][c] = idx + 1;
    }
    ships.push(cells);
  }

  for (const shipCells of ships) {
    for (const [r, c] of shipCells) {
      for (let dr = -1; dr <= 1; dr++) {
        for (let dc = -1; dc <= 1; dc++) {
          if (dr === 0 && dc === 0) continue;
          const nr = r + dr;
          const nc = c + dc;
          if (!_inBounds(nr, nc)) continue;
          if (board[nr][nc] === 0) continue;
          const found = shipCells.some(([sr, sc]) => sr === nr && sc === nc);
          if (!found) throw new Error("Ships cannot touch");
        }
      }
    }
  }

  if (!game.sides.includes(playerId)) {
    if (game.sides.length >= 2) throw new Error("Game full");
    game.sides.push(playerId);
    if (game.sides.length === 2) {
      game.currentTurn = game.sides[0];
    }
  }
  game.boards[playerId] = board;
  game.ships[playerId] = ships;
}

export function fire_shot(gameId: string, row: number, col: number): { result: string; game_over: boolean; winner: string | null } {
  const game = getGame(gameId);
  if (game.gameOver) throw new Error("Game already finished");
  if (!_inBounds(row, col)) throw new Error("Out of bounds");
  const shooter = game.currentTurn;
  if (!shooter || game.sides.length !== 2) {
    throw new Error("Both players must place ships before shooting");
  }
  const target = game.sides[0] === shooter ? game.sides[1] : game.sides[0];
  const targetBoard = game.boards[target];
  if (!targetBoard) throw new Error("Both players must place ships before shooting");
  if (targetBoard[row][col] < 0) throw new Error("Cell already shot");

  let result = "miss";
  const value = targetBoard[row][col];
  if (value > 0) {
    targetBoard[row][col] = -value;
    const ship = game.ships[target][value - 1];
    const sunk = ship.every(([sr, sc]: number[]) => targetBoard[sr][sc] < 0);
    result = sunk ? "sink" : "hit";
    const noShipsLeft = game.ships[target].every((s: number[][]) =>
      s.every(([sr, sc]: number[]) => targetBoard[sr][sc] < 0)
    );
    if (noShipsLeft) {
      game.gameOver = true;
      game.winner = shooter;
    }
  } else {
    targetBoard[row][col] = -999;
  }

  game.shots.push({ shooter, row, col, result });
  game.currentTurn = target;
  return {
    result,
    game_over: game.gameOver,
    winner: game.winner,
  };
}

export const createGame = create_game;
export const placeShips = place_ships;
export const fireShot = fire_shot;
ENGINE

cat > /app/db.ts << 'DBTS'
import * as path from "path";
import * as fs from "fs";
import Database from "better-sqlite3";

const DATA_DIR = "/app/data";
const DB_PATH = path.join(DATA_DIR, "games.db");

let _db: Database.Database | null = null;

function getDb(): Database.Database {
  if (!_db) {
    fs.mkdirSync(DATA_DIR, { recursive: true });
    _db = new Database(DB_PATH);
    _db.pragma("journal_mode = WAL");
  }
  return _db;
}

export function initDb(): void {
  const db = getDb();
  db.exec(`
    CREATE TABLE IF NOT EXISTS players (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS games (
      id TEXT PRIMARY KEY,
      player1_id TEXT NOT NULL,
      player2_id TEXT,
      state TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS shots (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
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
  `);
}

export function insertPlayer(playerId: string, name: string): void {
  const db = getDb();
  db.prepare("INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)").run(playerId, name);
}

export function createGameRecord(gameId: string, player1Id: string): void {
  const db = getDb();
  db.prepare("INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, ?, ?)").run(
    gameId, player1Id, null, "waiting"
  );
}

export function joinGameRecord(gameId: string, player2Id: string): void {
  const db = getDb();
  db.prepare("UPDATE games SET player2_id = ?, state = ? WHERE id = ?").run(
    player2Id, "active", gameId
  );
}

export function getGameRecord(gameId: string): any | null {
  const db = getDb();
  const row = db.prepare("SELECT id, player1_id, player2_id, state FROM games WHERE id = ?").get(gameId) as any;
  if (!row) return null;
  return {
    id: row.id,
    player1_id: row.player1_id,
    player2_id: row.player2_id,
    state: row.state,
  };
}

export function recordShot(gameId: string, shooterId: string, row: number, col: number, result: string): void {
  const db = getDb();
  db.prepare("INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)").run(
    gameId, shooterId, row, col, result
  );
}

export function getHistory(gameId: string): any[] {
  const db = getDb();
  const rows = db.prepare("SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC").all(gameId) as any[];
  return rows.map((r) => ({
    shooterId: r.shooter_id,
    row: r.row,
    col: r.col,
    result: r.result,
  }));
}

export function markFinished(gameId: string): void {
  const db = getDb();
  db.prepare("UPDATE games SET state = ? WHERE id = ?").run("finished", gameId);
}

export function updateScores(winnerId: string, loserId: string): void {
  const db = getDb();
  db.prepare(
    `INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1)
     ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1`
  ).run(winnerId);
  db.prepare(
    `INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1)
     ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1`
  ).run(loserId);
}

export function getScores(): any[] {
  const db = getDb();
  const rows = db.prepare(`
    SELECT p.id, p.name, COALESCE(s.wins, 0) as wins, COALESCE(s.total_games, 0) as total_games
    FROM players p
    LEFT JOIN scores s ON s.player_id = p.id
    ORDER BY p.id ASC
  `).all() as any[];
  return rows.map((r) => ({
    playerId: r.id,
    name: r.name,
    wins: r.wins,
    totalGames: r.total_games,
  }));
}
DBTS

cat > /app/server.ts << 'SERVER'
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { Module, Controller, Get, Post, Body, Param, Res, HttpCode, HttpException, HttpStatus } from "@nestjs/common";
import { Response } from "express";
import { create_game as createGame, place_ships as enginePlaceShips, fire_shot as engineFireShot, getGame } from "./game_engine";
import * as db from "./db";

db.initDb();

function _randomPlayerId(): string {
  return "pl_" + Date.now() + "_" + Math.random().toString(36).slice(2, 11);
}

function sideForPlayer(record: any, playerId: string): string | null {
  if (!record) return null;
  if (record.player1_id === playerId) return "p1";
  if (record.player2_id === playerId) return "p2";
  return null;
}

function sideToPlayer(record: any, side: string): string {
  return side === "p1" ? record.player1_id : record.player2_id;
}

@Controller()
class GameController {
  @Get("health")
  health() {
    return { status: "ok" };
  }

  @Post("register")
  @HttpCode(201)
  register(@Body() body: any) {
    const name = (body && body.name) || "Player";
    const playerId = _randomPlayerId();
    db.insertPlayer(playerId, name);
    return { playerId, name };
  }

  @Post("games")
  @HttpCode(201)
  createGame(@Body() body: any) {
    const playerId = body && body.playerId;
    if (!playerId) throw new HttpException({ error: "playerId required" }, HttpStatus.BAD_REQUEST);
    db.insertPlayer(playerId, playerId);
    const game = createGame();
    const gameId = game.id;
    db.createGameRecord(gameId, playerId);
    return { gameId, playerId, status: "waiting" };
  }

  @Post("games/:gameId/join")
  joinGame(@Param("gameId") gameId: string, @Body() body: any, @Res() res: Response) {
    const playerId = body && body.playerId;
    if (!playerId) return res.status(400).json({ error: "playerId required" });
    const record = db.getGameRecord(gameId);
    if (!record) return res.status(404).json({ error: "Game not found" });
    if (record.player2_id) return res.status(400).json({ error: "Game full" });
    db.insertPlayer(playerId, playerId);
    db.joinGameRecord(gameId, playerId);
    return res.status(200).json({ gameId, status: "active" });
  }

  @Post("games/:gameId/place")
  placeShips(@Param("gameId") gameId: string, @Body() body: any, @Res() res: Response) {
    const playerId = body && body.playerId;
    const ships = body && body.ships;
    if (!playerId || !ships) return res.status(400).json({ error: "playerId and ships required" });
    const record = db.getGameRecord(gameId);
    const side = sideForPlayer(record, playerId);
    if (!record || !side) return res.status(404).json({ error: "Game or player not found" });
    try {
      enginePlaceShips(gameId, side, ships);
      return res.status(200).json({ ok: true });
    } catch (e: any) {
      return res.status(400).json({ error: e.message });
    }
  }

  @Post("games/:gameId/shots")
  fireShot(@Param("gameId") gameId: string, @Body() body: any, @Res() res: Response) {
    const playerId = body && body.playerId;
    const row = body && body.row;
    const col = body && body.col;
    if (playerId == null || row == null || col == null) {
      return res.status(400).json({ error: "playerId, row, col required" });
    }
    const record = db.getGameRecord(gameId);
    const playerSide = sideForPlayer(record, playerId);
    if (!record || !playerSide) return res.status(404).json({ error: "Game or player not found" });
    try {
      const gameState = getGame(gameId);
      if (gameState.currentTurn !== playerSide) {
        return res.status(400).json({ error: "Not your turn" });
      }
      const shotResult = engineFireShot(gameId, row, col);
      db.recordShot(gameId, playerId, row, col, shotResult.result);

      let winnerPlayerId: string | null = null;
      if (shotResult.game_over && shotResult.winner) {
        winnerPlayerId = sideToPlayer(record, shotResult.winner);
        const loserSide = shotResult.winner === "p1" ? "p2" : "p1";
        const loserPlayerId = sideToPlayer(record, loserSide);
        db.updateScores(winnerPlayerId, loserPlayerId);
        db.markFinished(gameId);
      }
      return res.status(200).json({
        result: shotResult.result,
        gameOver: Boolean(shotResult.game_over),
        winner: winnerPlayerId,
      });
    } catch (e: any) {
      return res.status(400).json({ error: e.message });
    }
  }

  @Get("games/:gameId/history")
  getHistory(@Param("gameId") gameId: string, @Res() res: Response) {
    const record = db.getGameRecord(gameId);
    if (!record) return res.status(404).json({ error: "Game not found" });
    const history = db.getHistory(gameId);
    return res.status(200).json({ gameId, history });
  }

  @Get("games/:gameId")
  getGameRoute(@Param("gameId") gameId: string, @Res() res: Response) {
    const record = db.getGameRecord(gameId);
    if (!record) return res.status(404).json({ error: "Game not found" });
    let currentTurnPlayer: string | null = null;
    try {
      const game = getGame(gameId);
      currentTurnPlayer = sideToPlayer(record, game.currentTurn);
    } catch (_e) {
      return res.status(404).json({ error: "Game not found" });
    }
    return res.status(200).json({
      gameId: record.id,
      status: record.state,
      player1Id: record.player1_id,
      player2Id: record.player2_id,
      currentTurn: currentTurnPlayer,
    });
  }

  @Get("scores")
  getScores() {
    return { scores: db.getScores() };
  }
}

@Module({ controllers: [GameController] })
class AppModule {}

async function bootstrap() {
  const app = await NestFactory.create(AppModule, { logger: ["error", "warn"] });
  const port = parseInt(process.env.PORT || "5000", 10);
  await app.listen(port, "0.0.0.0");
  console.log(`Server listening on 0.0.0.0:${port}`);
}

bootstrap();
SERVER

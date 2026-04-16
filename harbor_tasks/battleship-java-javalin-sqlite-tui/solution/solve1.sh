#!/usr/bin/env bash
# Milestone 1: Game engine, SQLite persistence, Javalin API.

set -euo pipefail
mkdir -p /app /app/data /app/output
mkdir -p /app/src/main/java/com/battleship

cat > /app/src/main/java/com/battleship/Types.java << 'TYPES'
package com.battleship;

import java.util.List;
import java.util.Map;

public class Types {

    public record Placement(int row, int col, int length, String orientation) {}

    public record ShotResult(String result, boolean gameOver, String winner) {}

    public record GameRecord(String id, String player1Id, String player2Id, String state) {}

    public record ScoreEntry(String playerId, String name, int wins, int totalGames) {}

    public record HistoryEntry(String shooterId, int row, int col, String result) {}

    public static Placement placementFromMap(Map<String, Object> m) {
        int row = ((Number) m.get("row")).intValue();
        int col = ((Number) m.get("col")).intValue();
        int length = ((Number) m.get("length")).intValue();
        String orientation = (String) m.getOrDefault("orientation", "horizontal");
        return new Placement(row, col, length, orientation);
    }
}
TYPES

cat > /app/src/main/java/com/battleship/GameEngine.java << 'ENGINE'
package com.battleship;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

public class GameEngine {

    private static final int SIZE = 10;
    private static final int[] FLEET = {5, 4, 3, 3, 2};
    private static final Map<String, GameState> games = new ConcurrentHashMap<>();

    private static class GameState {
        String id;
        int[][] boards = new int[2][];
        @SuppressWarnings("unchecked")
        List<List<int[]>>[] ships = new List[2];
        List<String> sides = new ArrayList<>();
        String currentTurn = null;
        boolean gameOver = false;
        String winner = null;

        GameState(String id) {
            this.id = id;
        }
    }

    private static String randomId() {
        return "g_" + System.currentTimeMillis() + "_" +
            UUID.randomUUID().toString().replace("-", "").substring(0, 9);
    }

    public static Map<String, Object> createGame() {
        String gameId = randomId();
        games.put(gameId, new GameState(gameId));
        return Map.of("id", gameId);
    }

    public static GameState getGame(String gameId) {
        GameState g = games.get(gameId);
        if (g == null) throw new IllegalArgumentException("Game not found");
        return g;
    }

    private static List<int[]> cells(int row, int col, int length, String orientation) {
        List<int[]> out = new ArrayList<>();
        for (int i = 0; i < length; i++) {
            if ("horizontal".equals(orientation)) {
                out.add(new int[]{row, col + i});
            } else {
                out.add(new int[]{row + i, col});
            }
        }
        return out;
    }

    private static boolean inBounds(int row, int col) {
        return row >= 0 && row < SIZE && col >= 0 && col < SIZE;
    }

    public static synchronized void placeShips(String gameId, String playerId,
                                                List<Map<String, Object>> placements) {
        GameState game = getGame(gameId);
        if (placements == null || placements.size() != FLEET.length) {
            throw new IllegalArgumentException("Invalid fleet");
        }
        int[] expectedLens = FLEET.clone();
        int[] gotLens = new int[placements.size()];
        for (int i = 0; i < placements.size(); i++) {
            gotLens[i] = Types.placementFromMap(placements.get(i)).length();
        }
        java.util.Arrays.sort(expectedLens);
        java.util.Arrays.sort(gotLens);
        if (!java.util.Arrays.equals(expectedLens, gotLens)) {
            throw new IllegalArgumentException("Invalid fleet lengths");
        }

        int[] board = new int[SIZE * SIZE];
        List<List<int[]>> shipCells = new ArrayList<>();

        for (int idx = 0; idx < placements.size(); idx++) {
            Types.Placement p = Types.placementFromMap(placements.get(idx));
            if (!"horizontal".equals(p.orientation()) && !"vertical".equals(p.orientation())) {
                throw new IllegalArgumentException("Invalid orientation");
            }
            List<int[]> cs = cells(p.row(), p.col(), p.length(), p.orientation());
            for (int[] rc : cs) {
                if (!inBounds(rc[0], rc[1])) throw new IllegalArgumentException("Out of bounds");
                if (board[rc[0] * SIZE + rc[1]] != 0) throw new IllegalArgumentException("Overlap");
                board[rc[0] * SIZE + rc[1]] = idx + 1;
            }
            shipCells.add(cs);
        }

        for (List<int[]> sc : shipCells) {
            for (int[] rc : sc) {
                for (int dr = -1; dr <= 1; dr++) {
                    for (int dc = -1; dc <= 1; dc++) {
                        if (dr == 0 && dc == 0) continue;
                        int nr = rc[0] + dr, nc = rc[1] + dc;
                        if (!inBounds(nr, nc)) continue;
                        int val = board[nr * SIZE + nc];
                        if (val == 0) continue;
                        boolean partOfSameShip = false;
                        for (int[] c : sc) {
                            if (c[0] == nr && c[1] == nc) { partOfSameShip = true; break; }
                        }
                        if (!partOfSameShip) throw new IllegalArgumentException("Ships cannot touch");
                    }
                }
            }
        }

        int sideIndex;
        if (!game.sides.contains(playerId)) {
            if (game.sides.size() >= 2) throw new IllegalArgumentException("Game full");
            game.sides.add(playerId);
            sideIndex = game.sides.size() - 1;
            if (game.sides.size() == 2) {
                game.currentTurn = game.sides.get(0);
            }
        } else {
            sideIndex = game.sides.indexOf(playerId);
        }
        game.boards[sideIndex] = board;
        game.ships[sideIndex] = shipCells;
    }

    public static synchronized Types.ShotResult fireShot(String gameId, int row, int col) {
        GameState game = getGame(gameId);
        if (game.gameOver) throw new IllegalStateException("Game already finished");
        if (!inBounds(row, col)) throw new IllegalArgumentException("Out of bounds");
        String shooter = game.currentTurn;
        if (shooter == null || game.sides.size() != 2)
            throw new IllegalStateException("Both players must place ships before shooting");
        if (game.boards[0] == null || game.boards[1] == null)
            throw new IllegalStateException("Both players must place ships before shooting");
        if (game.ships[0] == null || game.ships[1] == null)
            throw new IllegalStateException("Both players must place ships before shooting");

        int shooterIdx = game.sides.indexOf(shooter);
        int targetIdx = shooterIdx == 0 ? 1 : 0;
        int[] targetBoard = game.boards[targetIdx];

        if (targetBoard[row * SIZE + col] < 0) {
            throw new IllegalStateException("Cell already shot");
        }

        String result = "miss";
        int value = targetBoard[row * SIZE + col];
        if (value > 0) {
            targetBoard[row * SIZE + col] = -value;
            List<int[]> ship = game.ships[targetIdx].get(value - 1);
            boolean sunk = ship.stream().allMatch(c -> targetBoard[c[0] * SIZE + c[1]] < 0);
            result = sunk ? "sink" : "hit";
            boolean noShipsLeft = game.ships[targetIdx].stream()
                .allMatch(s -> s.stream().allMatch(c -> targetBoard[c[0] * SIZE + c[1]] < 0));
            if (noShipsLeft) {
                game.gameOver = true;
                game.winner = shooter;
            }
        } else {
            targetBoard[row * SIZE + col] = -999;
        }

        game.currentTurn = game.sides.get(targetIdx);
        return new Types.ShotResult(result, game.gameOver, game.winner);
    }

    public static String getCurrentTurn(String gameId) {
        return getGame(gameId).currentTurn;
    }

    public static List<String> getSides(String gameId) {
        return getGame(gameId).sides;
    }
}
ENGINE

cat > /app/src/main/java/com/battleship/Db.java << 'DBCLASS'
package com.battleship;

import java.io.File;
import java.sql.*;
import java.util.ArrayList;
import java.util.List;

public class Db {

    private static final String DATA_DIR = "/app/data";
    private static final String DB_PATH = DATA_DIR + "/games.db";
    private static Connection conn = null;

    private static Connection getConn() throws SQLException {
        if (conn == null || conn.isClosed()) {
            new File(DATA_DIR).mkdirs();
            conn = DriverManager.getConnection("jdbc:sqlite:" + DB_PATH);
            conn.setAutoCommit(true);
        }
        return conn;
    }

    public static void initDb() {
        try {
            Connection c = getConn();
            try (Statement st = c.createStatement()) {
                st.executeUpdate("""
                    CREATE TABLE IF NOT EXISTS players (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL
                    )""");
                st.executeUpdate("""
                    CREATE TABLE IF NOT EXISTS games (
                        id TEXT PRIMARY KEY,
                        player1_id TEXT NOT NULL,
                        player2_id TEXT,
                        state TEXT NOT NULL
                    )""");
                st.executeUpdate("""
                    CREATE TABLE IF NOT EXISTS shots (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        game_id TEXT NOT NULL,
                        shooter_id TEXT NOT NULL,
                        row INTEGER NOT NULL,
                        col INTEGER NOT NULL,
                        result TEXT NOT NULL
                    )""");
                st.executeUpdate("""
                    CREATE TABLE IF NOT EXISTS scores (
                        player_id TEXT PRIMARY KEY,
                        wins INTEGER NOT NULL DEFAULT 0,
                        total_games INTEGER NOT NULL DEFAULT 0
                    )""");
            }
        } catch (SQLException e) {
            throw new RuntimeException("DB init failed", e);
        }
    }

    public static void insertPlayer(String playerId, String name) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement(
                    "INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)")) {
                ps.setString(1, playerId);
                ps.setString(2, name);
                ps.executeUpdate();
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static void createGameRecord(String gameId, String player1Id) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement(
                    "INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, ?, ?)")) {
                ps.setString(1, gameId);
                ps.setString(2, player1Id);
                ps.setNull(3, java.sql.Types.VARCHAR);
                ps.setString(4, "waiting");
                ps.executeUpdate();
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static void joinGameRecord(String gameId, String player2Id) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement(
                    "UPDATE games SET player2_id = ?, state = ? WHERE id = ?")) {
                ps.setString(1, player2Id);
                ps.setString(2, "active");
                ps.setString(3, gameId);
                ps.executeUpdate();
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static Types.GameRecord getGameRecord(String gameId) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement(
                    "SELECT id, player1_id, player2_id, state FROM games WHERE id = ?")) {
                ps.setString(1, gameId);
                ResultSet rs = ps.executeQuery();
                if (!rs.next()) return null;
                return new Types.GameRecord(
                    rs.getString(1), rs.getString(2), rs.getString(3), rs.getString(4));
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static void recordShot(String gameId, String shooterId, int row, int col, String result) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement(
                    "INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)")) {
                ps.setString(1, gameId);
                ps.setString(2, shooterId);
                ps.setInt(3, row);
                ps.setInt(4, col);
                ps.setString(5, result);
                ps.executeUpdate();
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static List<Types.HistoryEntry> getHistory(String gameId) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement(
                    "SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC")) {
                ps.setString(1, gameId);
                ResultSet rs = ps.executeQuery();
                List<Types.HistoryEntry> list = new ArrayList<>();
                while (rs.next()) {
                    list.add(new Types.HistoryEntry(
                        rs.getString(1), rs.getInt(2), rs.getInt(3), rs.getString(4)));
                }
                return list;
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static void markFinished(String gameId) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement(
                    "UPDATE games SET state = ? WHERE id = ?")) {
                ps.setString(1, "finished");
                ps.setString(2, gameId);
                ps.executeUpdate();
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static void updateScores(String winnerId, String loserId) {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement("""
                    INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1)
                    ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1""")) {
                ps.setString(1, winnerId);
                ps.executeUpdate();
            }
            try (PreparedStatement ps = c.prepareStatement("""
                    INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1)
                    ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1""")) {
                ps.setString(1, loserId);
                ps.executeUpdate();
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }

    public static List<Types.ScoreEntry> getScores() {
        try {
            Connection c = getConn();
            try (PreparedStatement ps = c.prepareStatement("""
                    SELECT p.id, p.name, COALESCE(s.wins, 0), COALESCE(s.total_games, 0)
                    FROM players p
                    LEFT JOIN scores s ON s.player_id = p.id
                    ORDER BY p.id ASC""")) {
                ResultSet rs = ps.executeQuery();
                List<Types.ScoreEntry> list = new ArrayList<>();
                while (rs.next()) {
                    list.add(new Types.ScoreEntry(
                        rs.getString(1), rs.getString(2), rs.getInt(3), rs.getInt(4)));
                }
                return list;
            }
        } catch (SQLException e) {
            throw new RuntimeException(e);
        }
    }
}
DBCLASS

cat > /app/src/main/java/com/battleship/ServerMain.java << 'SERVER'
package com.battleship;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonArray;
import com.google.gson.reflect.TypeToken;
import io.javalin.Javalin;
import io.javalin.http.Context;

import java.util.*;

public class ServerMain {

    private static final Gson gson = new com.google.gson.GsonBuilder().serializeNulls().create();

    private static String randomPlayerId() {
        return "pl_" + System.currentTimeMillis() + "_" +
            UUID.randomUUID().toString().replace("-", "").substring(0, 9);
    }

    private static String sideForPlayer(Types.GameRecord record, String playerId) {
        if (record == null) return null;
        if (playerId.equals(record.player1Id())) return "p1";
        if (playerId.equals(record.player2Id())) return "p2";
        return null;
    }

    private static String sideToPlayer(Types.GameRecord record, String side) {
        return "p1".equals(side) ? record.player1Id() : record.player2Id();
    }

    private static void jsonError(Context ctx, int status, String message) {
        ctx.status(status).contentType("application/json")
           .result(gson.toJson(Map.of("error", message)));
    }

    public static void main(String[] args) {
        Db.initDb();

        int port = Integer.parseInt(System.getenv().getOrDefault("PORT", "5000"));

        Javalin app = Javalin.create(config -> {
            config.showJavalinBanner = false;
        });

        app.get("/health", ctx -> {
            ctx.contentType("application/json").result(gson.toJson(Map.of("status", "ok")));
        });

        app.post("/register", ctx -> {
            JsonObject body = gson.fromJson(ctx.body(), JsonObject.class);
            String name = body != null && body.has("name") ? body.get("name").getAsString() : "Player";
            String playerId = randomPlayerId();
            Db.insertPlayer(playerId, name);
            ctx.status(201).contentType("application/json")
               .result(gson.toJson(Map.of("playerId", playerId, "name", name)));
        });

        app.post("/games", ctx -> {
            JsonObject body = gson.fromJson(ctx.body(), JsonObject.class);
            if (body == null || !body.has("playerId")) { jsonError(ctx, 400, "playerId required"); return; }
            String playerId = body.get("playerId").getAsString();
            Db.insertPlayer(playerId, playerId);
            Map<String, Object> game = GameEngine.createGame();
            String gameId = (String) game.get("id");
            Db.createGameRecord(gameId, playerId);
            Map<String, Object> resp = new LinkedHashMap<>();
            resp.put("gameId", gameId);
            resp.put("playerId", playerId);
            resp.put("status", "waiting");
            ctx.status(201).contentType("application/json").result(gson.toJson(resp));
        });

        app.post("/games/{gameId}/join", ctx -> {
            String gameId = ctx.pathParam("gameId");
            JsonObject body = gson.fromJson(ctx.body(), JsonObject.class);
            if (body == null || !body.has("playerId")) { jsonError(ctx, 400, "playerId required"); return; }
            String playerId = body.get("playerId").getAsString();
            Types.GameRecord record = Db.getGameRecord(gameId);
            if (record == null) { jsonError(ctx, 404, "Game not found"); return; }
            if (record.player2Id() != null) { jsonError(ctx, 400, "Game full"); return; }
            Db.insertPlayer(playerId, playerId);
            Db.joinGameRecord(gameId, playerId);
            ctx.contentType("application/json")
               .result(gson.toJson(Map.of("gameId", gameId, "status", "active")));
        });

        app.post("/games/{gameId}/place", ctx -> {
            String gameId = ctx.pathParam("gameId");
            JsonObject body = gson.fromJson(ctx.body(), JsonObject.class);
            if (body == null || !body.has("playerId") || !body.has("ships")) {
                jsonError(ctx, 400, "playerId and ships required"); return;
            }
            String playerId = body.get("playerId").getAsString();
            Types.GameRecord record = Db.getGameRecord(gameId);
            String side = sideForPlayer(record, playerId);
            if (record == null || side == null) { jsonError(ctx, 404, "Game or player not found"); return; }
            try {
                List<Map<String, Object>> ships = gson.fromJson(
                    body.get("ships"), new TypeToken<List<Map<String, Object>>>(){}.getType());
                GameEngine.placeShips(gameId, side, ships);
                ctx.contentType("application/json").result(gson.toJson(Map.of("ok", true)));
            } catch (Exception e) {
                jsonError(ctx, 400, e.getMessage());
            }
        });

        app.post("/games/{gameId}/shots", ctx -> {
            String gameId = ctx.pathParam("gameId");
            JsonObject body = gson.fromJson(ctx.body(), JsonObject.class);
            if (body == null || !body.has("playerId") || !body.has("row") || !body.has("col")) {
                jsonError(ctx, 400, "playerId, row, col required"); return;
            }
            String playerId = body.get("playerId").getAsString();
            int row = body.get("row").getAsInt();
            int col = body.get("col").getAsInt();
            Types.GameRecord record = Db.getGameRecord(gameId);
            String playerSide = sideForPlayer(record, playerId);
            if (record == null || playerSide == null) { jsonError(ctx, 404, "Game or player not found"); return; }
            try {
                String currentTurn = GameEngine.getCurrentTurn(gameId);
                if (!playerSide.equals(currentTurn)) { jsonError(ctx, 400, "Not your turn"); return; }
                Types.ShotResult shotResult = GameEngine.fireShot(gameId, row, col);
                Db.recordShot(gameId, playerId, row, col, shotResult.result());
                String winnerPlayerId = null;
                if (shotResult.gameOver() && shotResult.winner() != null) {
                    winnerPlayerId = sideToPlayer(record, shotResult.winner());
                    String loserSide = "p1".equals(shotResult.winner()) ? "p2" : "p1";
                    String loserPlayerId = sideToPlayer(record, loserSide);
                    Db.updateScores(winnerPlayerId, loserPlayerId);
                    Db.markFinished(gameId);
                }
                Map<String, Object> resp = new LinkedHashMap<>();
                resp.put("result", shotResult.result());
                resp.put("gameOver", shotResult.gameOver());
                resp.put("winner", winnerPlayerId);
                ctx.contentType("application/json").result(gson.toJson(resp));
            } catch (Exception e) {
                jsonError(ctx, 400, e.getMessage());
            }
        });

        app.get("/games/{gameId}", ctx -> {
            String gameId = ctx.pathParam("gameId");
            Types.GameRecord record = Db.getGameRecord(gameId);
            if (record == null) { jsonError(ctx, 404, "Game not found"); return; }
            Map<String, Object> resp = new LinkedHashMap<>();
            resp.put("gameId", record.id());
            resp.put("status", record.state());
            resp.put("player1Id", record.player1Id());
            resp.put("player2Id", record.player2Id());
            ctx.contentType("application/json").result(gson.toJson(resp));
        });

        app.get("/games/{gameId}/history", ctx -> {
            String gameId = ctx.pathParam("gameId");
            Types.GameRecord record = Db.getGameRecord(gameId);
            if (record == null) { jsonError(ctx, 404, "Game not found"); return; }
            List<Types.HistoryEntry> history = Db.getHistory(gameId);
            List<Map<String, Object>> entries = new ArrayList<>();
            for (Types.HistoryEntry h : history) {
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("shooterId", h.shooterId());
                m.put("row", h.row());
                m.put("col", h.col());
                m.put("result", h.result());
                entries.add(m);
            }
            ctx.contentType("application/json")
               .result(gson.toJson(Map.of("gameId", gameId, "history", entries)));
        });

        app.get("/scores", ctx -> {
            List<Types.ScoreEntry> scores = Db.getScores();
            List<Map<String, Object>> entries = new ArrayList<>();
            for (Types.ScoreEntry s : scores) {
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("playerId", s.playerId());
                m.put("name", s.name());
                m.put("wins", s.wins());
                m.put("totalGames", s.totalGames());
                entries.add(m);
            }
            ctx.contentType("application/json").result(gson.toJson(Map.of("scores", entries)));
        });

        app.start("0.0.0.0", port);
    }
}
SERVER

cd /app && mvn package -q -DskipTests 2>&1

chmod +x /app/scripts/server
ln -sf /app/scripts/server /app/server

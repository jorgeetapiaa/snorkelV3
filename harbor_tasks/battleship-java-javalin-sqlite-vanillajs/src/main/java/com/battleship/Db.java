package com.battleship;

import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;

public final class Db {

    private static final String DATA_DIR = "/app/data";
    private static final String DB_PATH = "/app/data/games.db";
    private static Connection conn;

    private Db() {}

    public static synchronized void initDb() throws Exception {
        Files.createDirectories(Path.of(DATA_DIR));
        if (conn == null || conn.isClosed()) {
            conn = DriverManager.getConnection("jdbc:sqlite:" + DB_PATH);
        }
        try (Statement st = conn.createStatement()) {
            st.executeUpdate(
                    "CREATE TABLE IF NOT EXISTS players ( id TEXT PRIMARY KEY, name TEXT NOT NULL );");
            st.executeUpdate(
                    "CREATE TABLE IF NOT EXISTS games ( id TEXT PRIMARY KEY, player1_id TEXT NOT NULL, player2_id TEXT, state TEXT NOT NULL );");
            st.executeUpdate(
                    "CREATE TABLE IF NOT EXISTS shots ( id INTEGER PRIMARY KEY AUTOINCREMENT, game_id TEXT NOT NULL, shooter_id TEXT NOT NULL, row INTEGER NOT NULL, col INTEGER NOT NULL, result TEXT NOT NULL );");
            st.executeUpdate(
                    "CREATE TABLE IF NOT EXISTS scores ( player_id TEXT PRIMARY KEY, wins INTEGER NOT NULL DEFAULT 0, total_games INTEGER NOT NULL DEFAULT 0 );");
        }
    }

    public static void insertPlayer(String playerId, String name) throws Exception {
        try (PreparedStatement ps =
                conn.prepareStatement("INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)")) {
            ps.setString(1, playerId);
            ps.setString(2, name);
            ps.executeUpdate();
        }
    }

    public static void createGameRecord(String gameId, String player1Id) throws Exception {
        try (PreparedStatement ps =
                conn.prepareStatement(
                        "INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, NULL, 'waiting')")) {
            ps.setString(1, gameId);
            ps.setString(2, player1Id);
            ps.executeUpdate();
        }
    }

    public static void joinGameRecord(String gameId, String player2Id) throws Exception {
        try (PreparedStatement ps =
                conn.prepareStatement("UPDATE games SET player2_id = ?, state = 'active' WHERE id = ?")) {
            ps.setString(1, player2Id);
            ps.setString(2, gameId);
            ps.executeUpdate();
        }
    }

    public static Types.GameRecord getGameRecord(String gameId) throws Exception {
        try (PreparedStatement ps =
                conn.prepareStatement("SELECT id, player1_id, player2_id, state FROM games WHERE id = ?")) {
            ps.setString(1, gameId);
            try (ResultSet rs = ps.executeQuery()) {
                if (rs.next()) {
                    String p2 = rs.getString("player2_id");
                    return new Types.GameRecord(
                            rs.getString("id"),
                            rs.getString("player1_id"),
                            p2 != null ? p2 : "",
                            rs.getString("state"),
                            true);
                }
            }
        }
        return new Types.GameRecord("", "", "", "", false);
    }

    public static void recordShot(String gameId, String shooterId, int row, int col, String result)
            throws Exception {
        try (PreparedStatement ps =
                conn.prepareStatement(
                        "INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)")) {
            ps.setString(1, gameId);
            ps.setString(2, shooterId);
            ps.setInt(3, row);
            ps.setInt(4, col);
            ps.setString(5, result);
            ps.executeUpdate();
        }
    }

    public static List<Types.HistoryEntry> getHistory(String gameId) throws Exception {
        List<Types.HistoryEntry> out = new ArrayList<>();
        try (PreparedStatement ps =
                conn.prepareStatement(
                        "SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC")) {
            ps.setString(1, gameId);
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) {
                    out.add(
                            new Types.HistoryEntry(
                                    rs.getString("shooter_id"),
                                    rs.getInt("row"),
                                    rs.getInt("col"),
                                    rs.getString("result")));
                }
            }
        }
        return out;
    }

    public static void markFinished(String gameId) throws Exception {
        try (PreparedStatement ps = conn.prepareStatement("UPDATE games SET state = 'finished' WHERE id = ?")) {
            ps.setString(1, gameId);
            ps.executeUpdate();
        }
    }

    public static void updateScores(String winnerId, String loserId) throws Exception {
        try (PreparedStatement ps =
                conn.prepareStatement(
                        """
                        INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1)
                        ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1
                        """
                                .trim())) {
            ps.setString(1, winnerId);
            ps.executeUpdate();
        }
        try (PreparedStatement ps =
                conn.prepareStatement(
                        """
                        INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1)
                        ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1
                        """
                                .trim())) {
            ps.setString(1, loserId);
            ps.executeUpdate();
        }
    }

    public static List<Types.ScoreEntry> getScores() throws Exception {
        List<Types.ScoreEntry> out = new ArrayList<>();
        try (Statement st = conn.createStatement();
                ResultSet rs =
                        st.executeQuery(
                                """
                                SELECT p.id, p.name, COALESCE(s.wins, 0), COALESCE(s.total_games, 0)
                                FROM players p LEFT JOIN scores s ON s.player_id = p.id ORDER BY p.id ASC
                                """
                                        .trim())) {
            while (rs.next()) {
                out.add(
                        new Types.ScoreEntry(
                                rs.getString(1),
                                rs.getString(2),
                                rs.getInt(3),
                                rs.getInt(4)));
            }
        }
        return out;
    }
}

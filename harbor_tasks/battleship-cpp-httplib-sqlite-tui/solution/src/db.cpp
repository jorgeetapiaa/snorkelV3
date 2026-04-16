#include "db.hpp"

#include <sqlite3.h>
#include <stdexcept>
#include <cstdio>
#include <sys/stat.h>

static const char* DATA_DIR = "/app/data";
static const char* DB_PATH = "/app/data/games.db";
static sqlite3* g_db = nullptr;

static void exec_sql(const char* sql) {
    char* err = nullptr;
    if (sqlite3_exec(g_db, sql, nullptr, nullptr, &err) != SQLITE_OK) {
        std::string msg = err ? err : "unknown error";
        sqlite3_free(err);
        throw std::runtime_error("SQL error: " + msg);
    }
}

void init_db() {
    mkdir(DATA_DIR, 0755);
    if (sqlite3_open(DB_PATH, &g_db) != SQLITE_OK) {
        throw std::runtime_error("Cannot open database");
    }
    exec_sql(
        "CREATE TABLE IF NOT EXISTS players ("
        "  id TEXT PRIMARY KEY,"
        "  name TEXT NOT NULL"
        ");"
        "CREATE TABLE IF NOT EXISTS games ("
        "  id TEXT PRIMARY KEY,"
        "  player1_id TEXT NOT NULL,"
        "  player2_id TEXT,"
        "  state TEXT NOT NULL"
        ");"
        "CREATE TABLE IF NOT EXISTS shots ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  game_id TEXT NOT NULL,"
        "  shooter_id TEXT NOT NULL,"
        "  row INTEGER NOT NULL,"
        "  col INTEGER NOT NULL,"
        "  result TEXT NOT NULL"
        ");"
        "CREATE TABLE IF NOT EXISTS scores ("
        "  player_id TEXT PRIMARY KEY,"
        "  wins INTEGER NOT NULL DEFAULT 0,"
        "  total_games INTEGER NOT NULL DEFAULT 0"
        ");"
    );
}

void insert_player(const std::string& player_id, const std::string& name) {
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db, "INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)", -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, player_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 2, name.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

void create_game_record(const std::string& game_id, const std::string& player1_id) {
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db,
        "INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, NULL, 'waiting')",
        -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, game_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 2, player1_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

void join_game_record(const std::string& game_id, const std::string& player2_id) {
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db,
        "UPDATE games SET player2_id = ?, state = 'active' WHERE id = ?",
        -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, player2_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 2, game_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

GameRecord get_game_record(const std::string& game_id) {
    GameRecord rec;
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db,
        "SELECT id, player1_id, player2_id, state FROM games WHERE id = ?",
        -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, game_id.c_str(), -1, SQLITE_TRANSIENT);
    if (sqlite3_step(stmt) == SQLITE_ROW) {
        rec.found = true;
        rec.id = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 0));
        rec.player1_id = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 1));
        const char* p2 = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 2));
        rec.player2_id = p2 ? p2 : "";
        rec.state = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 3));
    }
    sqlite3_finalize(stmt);
    return rec;
}

void record_shot(const std::string& game_id, const std::string& shooter_id,
                 int row, int col, const std::string& result) {
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db,
        "INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)",
        -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, game_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 2, shooter_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_bind_int(stmt, 3, row);
    sqlite3_bind_int(stmt, 4, col);
    sqlite3_bind_text(stmt, 5, result.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

std::vector<HistoryEntry> get_history(const std::string& game_id) {
    std::vector<HistoryEntry> out;
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db,
        "SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC",
        -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, game_id.c_str(), -1, SQLITE_TRANSIENT);
    while (sqlite3_step(stmt) == SQLITE_ROW) {
        HistoryEntry h;
        h.shooter_id = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 0));
        h.row = sqlite3_column_int(stmt, 1);
        h.col = sqlite3_column_int(stmt, 2);
        h.result = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 3));
        out.push_back(h);
    }
    sqlite3_finalize(stmt);
    return out;
}

void mark_finished(const std::string& game_id) {
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db, "UPDATE games SET state = 'finished' WHERE id = ?", -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, game_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

void update_scores(const std::string& winner_id, const std::string& loser_id) {
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db,
        "INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1) "
        "ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1",
        -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, winner_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);

    sqlite3_prepare_v2(g_db,
        "INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1) "
        "ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1",
        -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, loser_id.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

std::vector<ScoreEntry> get_scores() {
    std::vector<ScoreEntry> out;
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(g_db,
        "SELECT p.id, p.name, COALESCE(s.wins, 0), COALESCE(s.total_games, 0) "
        "FROM players p LEFT JOIN scores s ON s.player_id = p.id ORDER BY p.id ASC",
        -1, &stmt, nullptr);
    while (sqlite3_step(stmt) == SQLITE_ROW) {
        ScoreEntry s;
        s.player_id = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 0));
        s.name = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 1));
        s.wins = sqlite3_column_int(stmt, 2);
        s.total_games = sqlite3_column_int(stmt, 3);
        out.push_back(s);
    }
    sqlite3_finalize(stmt);
    return out;
}

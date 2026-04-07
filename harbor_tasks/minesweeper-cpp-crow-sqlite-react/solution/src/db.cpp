#include "db.hpp"

#include <filesystem>
#include <sqlite3.h>
#include <stdexcept>
#include <string>

static const char* DB_PATH = "/app/data/games.db";
static sqlite3* db = nullptr;

void initDb() {
    if (db) return;
    std::filesystem::create_directories("/app/data");
    int rc = sqlite3_open(DB_PATH, &db);
    if (rc != SQLITE_OK) {
        throw std::runtime_error("Failed to open database");
    }
    const char* sql =
        "CREATE TABLE IF NOT EXISTS games ("
        "id TEXT PRIMARY KEY, "
        "state TEXT NOT NULL);";
    char* err = nullptr;
    rc = sqlite3_exec(db, sql, nullptr, nullptr, &err);
    if (rc != SQLITE_OK) {
        std::string msg = err ? err : "unknown error";
        sqlite3_free(err);
        throw std::runtime_error("Failed to create table: " + msg);
    }
}

void createGameRecord(const std::string& gameId) {
    initDb();
    const char* sql = "INSERT OR REPLACE INTO games (id, state) VALUES (?, ?)";
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(db, sql, -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, gameId.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 2, "active", -1, SQLITE_STATIC);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

void updateGameState(const std::string& gameId, const std::string& state) {
    initDb();
    const char* sql = "UPDATE games SET state = ? WHERE id = ?";
    sqlite3_stmt* stmt;
    sqlite3_prepare_v2(db, sql, -1, &stmt, nullptr);
    sqlite3_bind_text(stmt, 1, state.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(stmt, 2, gameId.c_str(), -1, SQLITE_TRANSIENT);
    sqlite3_step(stmt);
    sqlite3_finalize(stmt);
}

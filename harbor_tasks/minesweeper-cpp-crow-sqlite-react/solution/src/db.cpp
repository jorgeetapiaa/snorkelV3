#include "src/db.hpp"

#include <filesystem>
#include <optional>
#include <stdexcept>
#include <utility>

namespace minesweeper {
namespace {

constexpr const char* DB_PATH = "/app/data/games.db";

sqlite3* global_db = nullptr;

void run_sql(sqlite3* db, const char* sql) {
    char* error_message = nullptr;
    const int rc = sqlite3_exec(db, sql, nullptr, nullptr, &error_message);
    if (rc != SQLITE_OK) {
        std::string message = error_message == nullptr ? "sqlite error" : error_message;
        sqlite3_free(error_message);
        throw std::runtime_error(message);
    }
}

void bind_text_or_throw(sqlite3_stmt* statement, int index, const std::string& value) {
    const int rc = sqlite3_bind_text(statement, index, value.c_str(), -1, SQLITE_TRANSIENT);
    if (rc != SQLITE_OK) {
        throw std::runtime_error(sqlite3_errstr(rc));
    }
}

void step_and_finalize(sqlite3* db, sqlite3_stmt* statement) {
    const int rc = sqlite3_step(statement);
    if (rc != SQLITE_DONE) {
        const std::string message = sqlite3_errmsg(db);
        sqlite3_finalize(statement);
        throw std::runtime_error(message);
    }
    sqlite3_finalize(statement);
}

}  // namespace

sqlite3* init_db() {
    if (global_db != nullptr) {
        return global_db;
    }

    std::filesystem::create_directories("/app/data");
    if (sqlite3_open(DB_PATH, &global_db) != SQLITE_OK) {
        const std::string message = sqlite3_errmsg(global_db);
        sqlite3_close(global_db);
        global_db = nullptr;
        throw std::runtime_error(message);
    }

    run_sql(
        global_db,
        "CREATE TABLE IF NOT EXISTS games ("
        "id TEXT PRIMARY KEY,"
        "state TEXT NOT NULL"
        ");"
    );
    return global_db;
}

void create_game_record(const std::string& game_id) {
    sqlite3* db = init_db();
    sqlite3_stmt* statement = nullptr;
    const char* sql = "INSERT OR REPLACE INTO games (id, state) VALUES (?, ?);";
    if (sqlite3_prepare_v2(db, sql, -1, &statement, nullptr) != SQLITE_OK) {
        throw std::runtime_error(sqlite3_errmsg(db));
    }
    bind_text_or_throw(statement, 1, game_id);
    bind_text_or_throw(statement, 2, "active");
    step_and_finalize(db, statement);
}

void update_game_state(const std::string& game_id, const std::string& state) {
    sqlite3* db = init_db();
    sqlite3_stmt* statement = nullptr;
    const char* sql = "UPDATE games SET state = ? WHERE id = ?;";
    if (sqlite3_prepare_v2(db, sql, -1, &statement, nullptr) != SQLITE_OK) {
        throw std::runtime_error(sqlite3_errmsg(db));
    }
    bind_text_or_throw(statement, 1, state);
    bind_text_or_throw(statement, 2, game_id);
    step_and_finalize(db, statement);
}

std::optional<std::pair<std::string, std::string>> find_game_record(const std::string& game_id) {
    sqlite3* db = init_db();
    sqlite3_stmt* statement = nullptr;
    const char* sql = "SELECT id, state FROM games WHERE id = ?;";
    if (sqlite3_prepare_v2(db, sql, -1, &statement, nullptr) != SQLITE_OK) {
        throw std::runtime_error(sqlite3_errmsg(db));
    }
    bind_text_or_throw(statement, 1, game_id);
    const int rc = sqlite3_step(statement);
    if (rc == SQLITE_ROW) {
        std::string id = reinterpret_cast<const char*>(sqlite3_column_text(statement, 0));
        std::string state = reinterpret_cast<const char*>(sqlite3_column_text(statement, 1));
        sqlite3_finalize(statement);
        return std::make_pair(std::move(id), std::move(state));
    }
    sqlite3_finalize(statement);
    return std::nullopt;
}

}  // namespace minesweeper

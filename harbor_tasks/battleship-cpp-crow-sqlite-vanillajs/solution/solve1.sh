#!/usr/bin/env bash
# Milestone 1: C++ game engine, SQLite persistence, Crow API.

set -euo pipefail
mkdir -p /app /app/data /app/output /app/src

cat > /app/src/types.hpp << 'TYPES'
#pragma once

#include <mutex>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

constexpr int BOARD_SIZE = 10;

inline const std::vector<int> FLEET = {5, 4, 3, 3, 2};

struct Cell { int r, c; };

struct Placement {
    int row;
    int col;
    int length;
    std::string orientation;
};

struct ShotResult {
    std::string result;
    bool game_over = false;
    std::optional<std::string> winner;
};

struct ShotRecord {
    std::string shooter;
    int row;
    int col;
    std::string result;
};

struct Game {
    std::string id;
    std::unordered_map<std::string, std::vector<std::vector<int>>> boards;
    std::unordered_map<std::string, std::vector<std::vector<Cell>>> ships;
    std::vector<std::string> sides;
    std::string current_turn;
    std::vector<ShotRecord> shots;
    bool game_over = false;
    std::optional<std::string> winner;
    std::mutex mu;
};
TYPES

cat > /app/src/engine.hpp << 'ENGINEH'
#pragma once

#include "types.hpp"

#include <string>
#include <vector>

std::string create_game();

std::string place_ships(const std::string& game_id, const std::string& player_id,
                        const std::vector<Placement>& placements);

ShotResult fire_shot(const std::string& game_id, int row, int col);

struct GameInfo {
    std::string id;
    std::string current_turn;
    std::vector<std::string> sides;
};
GameInfo get_game_info(const std::string& game_id);

bool game_exists(const std::string& game_id);
ENGINEH

cat > /app/src/engine.cpp << 'ENGINECPP'
#include "engine.hpp"

#include <algorithm>
#include <chrono>
#include <memory>
#include <mutex>
#include <random>
#include <sstream>
#include <stdexcept>
#include <unordered_map>

static std::unordered_map<std::string, std::unique_ptr<Game>> g_games;
static std::mutex g_games_mu;

static std::string random_id() {
    static const char chars[] = "abcdefghijklmnopqrstuvwxyz0123456789";
    static thread_local std::mt19937 rng(
        static_cast<unsigned>(std::chrono::steady_clock::now().time_since_epoch().count()));
    std::string s(9, ' ');
    for (auto& c : s) c = chars[rng() % (sizeof(chars) - 1)];
    auto now = std::chrono::system_clock::now().time_since_epoch();
    auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(now).count();
    std::ostringstream oss;
    oss << "g_" << ns << "_" << s;
    return oss.str();
}

static bool in_bounds(int r, int c) {
    return r >= 0 && r < BOARD_SIZE && c >= 0 && c < BOARD_SIZE;
}

std::string create_game() {
    auto id = random_id();
    auto g = std::make_unique<Game>();
    g->id = id;
    std::lock_guard<std::mutex> lock(g_games_mu);
    g_games[id] = std::move(g);
    return id;
}

bool game_exists(const std::string& game_id) {
    std::lock_guard<std::mutex> lock(g_games_mu);
    return g_games.count(game_id) > 0;
}

static Game* get_game(const std::string& game_id) {
    std::lock_guard<std::mutex> lock(g_games_mu);
    auto it = g_games.find(game_id);
    if (it == g_games.end()) return nullptr;
    return it->second.get();
}

std::string place_ships(const std::string& game_id, const std::string& player_id,
                        const std::vector<Placement>& placements) {
    Game* g = get_game(game_id);
    if (!g) return "Game not found";
    std::lock_guard<std::mutex> lock(g->mu);

    if (placements.size() != FLEET.size()) return "Invalid fleet";
    auto expected = FLEET;
    std::sort(expected.begin(), expected.end());
    std::vector<int> got;
    for (auto& p : placements) got.push_back(p.length);
    std::sort(got.begin(), got.end());
    if (got != expected) return "Invalid fleet lengths";

    std::vector<std::vector<int>> board(BOARD_SIZE, std::vector<int>(BOARD_SIZE, 0));
    std::vector<std::vector<Cell>> ship_cells;

    for (size_t idx = 0; idx < placements.size(); ++idx) {
        auto& p = placements[idx];
        std::string orient = p.orientation.empty() ? "horizontal" : p.orientation;
        if (orient != "horizontal" && orient != "vertical") return "Invalid orientation";

        std::vector<Cell> flat;
        for (int i = 0; i < p.length; ++i) {
            int r = (orient == "horizontal") ? p.row : p.row + i;
            int c = (orient == "horizontal") ? p.col + i : p.col;
            if (!in_bounds(r, c)) return "Out of bounds";
            if (board[r][c] != 0) return "Overlap";
            board[r][c] = static_cast<int>(idx) + 1;
            flat.push_back({r, c});
        }
        ship_cells.push_back(flat);
    }

    for (auto& sc : ship_cells) {
        for (auto& cell : sc) {
            for (int dr = -1; dr <= 1; ++dr) {
                for (int dc = -1; dc <= 1; ++dc) {
                    if (dr == 0 && dc == 0) continue;
                    int nr = cell.r + dr, nc = cell.c + dc;
                    if (!in_bounds(nr, nc)) continue;
                    if (board[nr][nc] == 0) continue;
                    bool in_this_ship = false;
                    for (auto& s : sc) {
                        if (s.r == nr && s.c == nc) { in_this_ship = true; break; }
                    }
                    if (!in_this_ship) return "Ships cannot touch";
                }
            }
        }
    }

    bool found = false;
    for (auto& s : g->sides) {
        if (s == player_id) { found = true; break; }
    }
    if (!found) {
        if (g->sides.size() >= 2) return "Game full";
        g->sides.push_back(player_id);
        if (g->sides.size() == 2) g->current_turn = g->sides[0];
    }
    g->boards[player_id] = board;
    g->ships[player_id] = ship_cells;
    return "";
}

ShotResult fire_shot(const std::string& game_id, int row, int col) {
    Game* g = get_game(game_id);
    if (!g) throw std::runtime_error("Game not found");
    std::lock_guard<std::mutex> lock(g->mu);

    if (g->game_over) throw std::runtime_error("Game already finished");
    if (!in_bounds(row, col)) throw std::runtime_error("Out of bounds");

    auto& shooter = g->current_turn;
    if (shooter.empty() || g->sides.size() != 2)
        throw std::runtime_error("Both players must place ships before shooting");

    std::string target = (g->sides[0] == shooter) ? g->sides[1] : g->sides[0];
    auto board_it = g->boards.find(target);
    if (board_it == g->boards.end())
        throw std::runtime_error("Both players must place ships before shooting");

    auto& target_board = board_it->second;
    if (target_board[row][col] < 0)
        throw std::runtime_error("Cell already shot");

    std::string result = "miss";
    int value = target_board[row][col];
    if (value > 0) {
        target_board[row][col] = -value;
        auto& ship = g->ships[target][value - 1];
        bool sunk = true;
        for (auto& c : ship) {
            if (target_board[c.r][c.c] >= 0) { sunk = false; break; }
        }
        result = sunk ? "sink" : "hit";

        bool no_ships_left = true;
        for (auto& s : g->ships[target]) {
            for (auto& c : s) {
                if (target_board[c.r][c.c] >= 0) { no_ships_left = false; break; }
            }
            if (!no_ships_left) break;
        }
        if (no_ships_left) {
            g->game_over = true;
            g->winner = shooter;
        }
    } else {
        target_board[row][col] = -999;
    }

    g->shots.push_back({shooter, row, col, result});
    g->current_turn = target;

    ShotResult sr;
    sr.result = result;
    sr.game_over = g->game_over;
    if (g->game_over && g->winner.has_value()) sr.winner = g->winner;
    return sr;
}

GameInfo get_game_info(const std::string& game_id) {
    Game* g = get_game(game_id);
    if (!g) throw std::runtime_error("Game not found");
    std::lock_guard<std::mutex> lock(g->mu);
    return {g->id, g->current_turn, g->sides};
}
ENGINECPP

cat > /app/src/db.hpp << 'DBHPP'
#pragma once

#include <string>
#include <vector>

void init_db();
void insert_player(const std::string& player_id, const std::string& name);
void create_game_record(const std::string& game_id, const std::string& player1_id);
void join_game_record(const std::string& game_id, const std::string& player2_id);

struct GameRecord {
    std::string id;
    std::string player1_id;
    std::string player2_id;
    std::string state;
    bool found = false;
};
GameRecord get_game_record(const std::string& game_id);

void record_shot(const std::string& game_id, const std::string& shooter_id,
                 int row, int col, const std::string& result);

struct HistoryEntry {
    std::string shooter_id;
    int row;
    int col;
    std::string result;
};
std::vector<HistoryEntry> get_history(const std::string& game_id);

void mark_finished(const std::string& game_id);
void update_scores(const std::string& winner_id, const std::string& loser_id);

struct ScoreEntry {
    std::string player_id;
    std::string name;
    int wins;
    int total_games;
};
std::vector<ScoreEntry> get_scores();
DBHPP

cat > /app/src/db.cpp << 'DBCPP'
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
DBCPP

cat > /app/src/server.cpp << 'SERVERCPP'
#define CROW_MAIN
#include <crow.h>

#include "db.hpp"
#include "engine.hpp"
#include "types.hpp"

#include <chrono>
#include <cstdlib>
#include <random>
#include <string>

namespace {

void add_cors_headers(crow::response& response) {
    response.set_header("Access-Control-Allow-Origin", "*");
    response.set_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
    response.set_header("Access-Control-Allow-Headers", "Content-Type");
}

crow::response json_response(int status_code, crow::json::wvalue payload) {
    crow::response response(status_code);
    response.set_header("Content-Type", "application/json");
    add_cors_headers(response);
    response.write(payload.dump());
    return response;
}

crow::response json_error(int status_code, const std::string& message) {
    crow::json::wvalue body;
    body["error"] = message;
    return json_response(status_code, std::move(body));
}

std::string rand_str(int n) {
    static const char chars[] = "abcdefghijklmnopqrstuvwxyz0123456789";
    static thread_local std::mt19937 rng(
        static_cast<unsigned>(std::chrono::steady_clock::now().time_since_epoch().count()));
    std::string s(n, ' ');
    for (auto& c : s) c = chars[rng() % (sizeof(chars) - 1)];
    return s;
}

std::string make_player_id() {
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
    return "pl_" + std::to_string(ms) + "_" + rand_str(9);
}

int read_port() {
    const char* raw = std::getenv("PORT");
    if (!raw) return 5000;
    try { return std::stoi(raw); } catch (...) { return 5000; }
}

std::string side_for_player(const GameRecord& rec, const std::string& pid) {
    if (rec.player1_id == pid) return "p1";
    if (!rec.player2_id.empty() && rec.player2_id == pid) return "p2";
    return "";
}

std::string side_to_player(const GameRecord& rec, const std::string& side) {
    if (side == "p1") return rec.player1_id;
    if (side == "p2") return rec.player2_id;
    return "";
}

}

int main() {
    init_db();
    crow::SimpleApp app;

    CROW_ROUTE(app, "/health")([] {
        crow::json::wvalue body; body["status"] = "ok";
        return json_response(200, std::move(body));
    });

    CROW_ROUTE(app, "/register").methods(crow::HTTPMethod::POST)([](const crow::request& req) {
        std::string name = "Player";
        try {
            auto body = crow::json::load(req.body);
            if (body && body.has("name") && body["name"].t() == crow::json::type::String) {
                std::string n = body["name"].s();
                if (!n.empty()) name = n;
            }
        } catch (...) {}
        auto pid = make_player_id();
        insert_player(pid, name);
        crow::json::wvalue resp;
        resp["playerId"] = pid;
        resp["name"] = name;
        return json_response(201, std::move(resp));
    });

    CROW_ROUTE(app, "/games").methods(crow::HTTPMethod::POST)([](const crow::request& req) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || body["playerId"].t() != crow::json::type::String)
            return json_error(400, "playerId required");
        std::string player_id = body["playerId"].s();
        if (player_id.empty()) return json_error(400, "playerId required");
        insert_player(player_id, player_id);
        auto game_id = create_game();
        create_game_record(game_id, player_id);
        crow::json::wvalue resp;
        resp["gameId"] = game_id;
        resp["playerId"] = player_id;
        resp["status"] = "waiting";
        return json_response(201, std::move(resp));
    });

    CROW_ROUTE(app, "/games/<string>/join").methods(crow::HTTPMethod::POST)(
        [](const crow::request& req, const std::string& game_id) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || body["playerId"].t() != crow::json::type::String)
            return json_error(400, "playerId required");
        std::string player_id = body["playerId"].s();
        if (player_id.empty()) return json_error(400, "playerId required");
        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game not found");
        if (!rec.player2_id.empty()) return json_error(400, "Game full");
        insert_player(player_id, player_id);
        join_game_record(game_id, player_id);
        crow::json::wvalue resp;
        resp["gameId"] = game_id;
        resp["status"] = "active";
        return json_response(200, std::move(resp));
    });

    CROW_ROUTE(app, "/games/<string>/place").methods(crow::HTTPMethod::POST)(
        [](const crow::request& req, const std::string& game_id) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || !body.has("ships"))
            return json_error(400, "playerId and ships required");
        std::string player_id = body["playerId"].s();
        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game or player not found");
        auto side = side_for_player(rec, player_id);
        if (side.empty()) return json_error(404, "Game or player not found");
        std::vector<Placement> placements;
        auto& ships_arr = body["ships"];
        for (std::size_t i = 0; i < ships_arr.size(); ++i) {
            Placement p;
            p.row = ships_arr[i].has("row") ? static_cast<int>(ships_arr[i]["row"].i()) : 0;
            p.col = ships_arr[i].has("col") ? static_cast<int>(ships_arr[i]["col"].i()) : 0;
            p.length = ships_arr[i].has("length") ? static_cast<int>(ships_arr[i]["length"].i()) : 0;
            p.orientation = ships_arr[i].has("orientation") ? std::string(ships_arr[i]["orientation"].s()) : "horizontal";
            placements.push_back(p);
        }
        auto err = place_ships(game_id, side, placements);
        if (!err.empty()) return json_error(400, err);
        crow::json::wvalue resp; resp["ok"] = true;
        return json_response(200, std::move(resp));
    });

    CROW_ROUTE(app, "/games/<string>/shots").methods(crow::HTTPMethod::POST)(
        [](const crow::request& req, const std::string& game_id) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || !body.has("row") || !body.has("col"))
            return json_error(400, "playerId, row, col required");
        std::string player_id = body["playerId"].s();
        int row = static_cast<int>(body["row"].i());
        int col = static_cast<int>(body["col"].i());
        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game or player not found");
        auto player_side = side_for_player(rec, player_id);
        if (player_side.empty()) return json_error(404, "Game or player not found");
        try {
            auto info = get_game_info(game_id);
            if (info.current_turn != player_side)
                return json_error(400, "Not your turn");
        } catch (...) {
            return json_error(404, "Game not found");
        }
        try {
            auto sr = fire_shot(game_id, row, col);
            record_shot(game_id, player_id, row, col, sr.result);
            crow::json::wvalue resp;
            resp["result"] = sr.result;
            resp["gameOver"] = sr.game_over;
            if (sr.game_over && sr.winner.has_value()) {
                auto winner_player_id = side_to_player(rec, sr.winner.value());
                resp["winner"] = winner_player_id;
                std::string loser_side = (sr.winner.value() == "p2") ? "p1" : "p2";
                auto loser_player_id = side_to_player(rec, loser_side);
                if (!winner_player_id.empty() && !loser_player_id.empty())
                    update_scores(winner_player_id, loser_player_id);
                mark_finished(game_id);
            } else {
                resp["winner"] = nullptr;
            }
            return json_response(200, std::move(resp));
        } catch (const std::exception& e) {
            return json_error(400, e.what());
        }
    });

    CROW_ROUTE(app, "/games/<string>/history")([](const std::string& game_id) {
        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game not found");
        auto history = get_history(game_id);
        crow::json::wvalue::list hist_arr;
        for (auto& h : history) {
            crow::json::wvalue entry;
            entry["shooterId"] = h.shooter_id;
            entry["row"] = h.row;
            entry["col"] = h.col;
            entry["result"] = h.result;
            hist_arr.push_back(std::move(entry));
        }
        crow::json::wvalue resp;
        resp["gameId"] = game_id;
        resp["history"] = std::move(hist_arr);
        return json_response(200, std::move(resp));
    });

    CROW_ROUTE(app, "/games/<string>")([](const std::string& game_id) {
        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game not found");
        std::string current_turn_player;
        try {
            auto info = get_game_info(game_id);
            current_turn_player = side_to_player(rec, info.current_turn);
        } catch (...) {}
        crow::json::wvalue resp;
        resp["gameId"] = rec.id;
        resp["status"] = rec.state;
        resp["player1Id"] = rec.player1_id;
        if (rec.player2_id.empty()) { resp["player2Id"] = nullptr; }
        else { resp["player2Id"] = rec.player2_id; }
        resp["currentTurn"] = current_turn_player;
        return json_response(200, std::move(resp));
    });

    CROW_ROUTE(app, "/scores")([] {
        auto scores = get_scores();
        crow::json::wvalue::list arr;
        for (auto& s : scores) {
            crow::json::wvalue entry;
            entry["playerId"] = s.player_id;
            entry["name"] = s.name;
            entry["wins"] = s.wins;
            entry["totalGames"] = s.total_games;
            arr.push_back(std::move(entry));
        }
        crow::json::wvalue resp;
        resp["scores"] = std::move(arr);
        return json_response(200, std::move(resp));
    });

    CROW_ROUTE(app, "/")([] { return json_error(404, "Not found"); });
    CROW_ROUTE(app, "/<path>")([](const std::string&) { return json_error(404, "Not found"); });

    app.loglevel(crow::LogLevel::Warning);
    app.port(read_port()).bindaddr("0.0.0.0").multithreaded().run();
    return 0;
}
SERVERCPP

cat > /app/Makefile << 'MAKEFILE'
CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -pedantic -pthread
INCLUDES := -I/app -I/usr/local/include

.PHONY: all clean

all: server

server: src/server.cpp src/engine.cpp src/db.cpp src/engine.hpp src/db.hpp src/types.hpp
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/server.cpp src/engine.cpp src/db.cpp -lsqlite3 -lpthread -o /app/server

clean:
	rm -f /app/server
MAKEFILE

cd /app
make clean || true
make all

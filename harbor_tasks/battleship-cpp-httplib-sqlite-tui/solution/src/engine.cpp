#include "engine.hpp"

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
    for (size_t i = 0; i < FLEET.size(); ++i) {
        if (placements[i].length != FLEET[i]) return "Invalid fleet lengths";
    }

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

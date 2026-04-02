#pragma once

#include <mutex>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

constexpr int BOARD_SIZE = 10;

inline const std::vector<int> FLEET = {5, 4, 3, 3, 2};

struct Cell {
    int r, c;
};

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

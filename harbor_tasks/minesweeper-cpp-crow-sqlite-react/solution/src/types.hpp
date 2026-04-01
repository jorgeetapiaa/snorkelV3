#pragma once

#include <string>
#include <vector>

namespace minesweeper {

constexpr int BOARD_SIZE = 16;
constexpr int MINE_COUNT = 40;

struct Cell {
    bool mine = false;
    int adjacent = 0;
    bool revealed = false;
    bool flagged = false;
};

struct Game {
    std::string id;
    std::vector<std::vector<Cell>> board;
    bool game_over = false;
    bool won = false;
    bool lost = false;
    bool first_reveal_done = false;
};

}  // namespace minesweeper

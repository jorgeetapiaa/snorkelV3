#pragma once

#include <string>
#include <vector>

constexpr int BOARD_SIZE = 16;
constexpr int MINE_COUNT = 40;

struct Cell {
    bool mine = false;
    bool revealed = false;
    bool flagged = false;
    int adjacent = 0;
};

struct Game {
    std::string id;
    std::vector<std::vector<Cell>> board;
    bool gameOver = false;
    bool won = false;
    bool lost = false;
    bool firstRevealDone = false;
};

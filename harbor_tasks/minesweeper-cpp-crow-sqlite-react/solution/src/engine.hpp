#pragma once

#include "src/types.hpp"

#include <vector>

namespace minesweeper {

Game create_game();
void reveal_cell(Game& game, int row, int col);
void toggle_flag(Game& game, int row, int col);
std::vector<std::vector<int>> get_visible_board(const Game& game);

}  // namespace minesweeper

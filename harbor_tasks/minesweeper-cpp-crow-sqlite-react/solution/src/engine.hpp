#pragma once

#include "types.hpp"
#include <string>
#include <vector>

Game& createGame();
Game* getGame(const std::string& gameId);
std::vector<std::vector<int>> getVisibleBoard(const Game& game);
void revealCell(Game& game, int row, int col);
void toggleFlag(Game& game, int row, int col);

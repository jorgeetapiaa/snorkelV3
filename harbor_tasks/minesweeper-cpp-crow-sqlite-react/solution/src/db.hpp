#pragma once

#include <sqlite3.h>

#include <string>

namespace minesweeper {

sqlite3* init_db();
void create_game_record(const std::string& game_id);
void update_game_state(const std::string& game_id, const std::string& state);

}  // namespace minesweeper

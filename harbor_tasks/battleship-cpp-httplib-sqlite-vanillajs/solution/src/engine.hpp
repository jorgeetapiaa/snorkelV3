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

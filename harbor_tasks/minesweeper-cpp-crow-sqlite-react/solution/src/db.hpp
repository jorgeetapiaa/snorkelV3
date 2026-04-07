#pragma once

#include <string>

void initDb();
void createGameRecord(const std::string& gameId);
void updateGameState(const std::string& gameId, const std::string& state);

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

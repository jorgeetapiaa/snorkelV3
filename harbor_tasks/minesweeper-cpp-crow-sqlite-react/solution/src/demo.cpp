#include "httplib.h"
#include "nlohmann/json.hpp"

#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <random>
#include <string>
#include <utility>
#include <vector>

using json = nlohmann::json;

static std::pair<int, int> pickRandomCell(const json& board, int value) {
    std::vector<std::pair<int, int>> cells;
    for (int r = 0; r < static_cast<int>(board.size()); ++r) {
        for (int c = 0; c < static_cast<int>(board[r].size()); ++c) {
            if (board[r][c].get<int>() == value) {
                cells.push_back({r, c});
            }
        }
    }
    if (cells.empty()) return {-1, -1};
    static std::random_device rd;
    static std::mt19937 gen(rd());
    std::uniform_int_distribution<int> dist(0, static_cast<int>(cells.size()) - 1);
    return cells[dist(gen)];
}

int main() {
    const char* api_base = std::getenv("API_BASE_URL");
    std::string base = api_base ? api_base : "http://127.0.0.1:5000";

    httplib::Client cli(base);
    cli.set_connection_timeout(5);
    cli.set_read_timeout(10);

    auto res = cli.Post("/games");
    if (!res || res->status != 201) {
        std::cerr << "Failed to create game" << std::endl;
        return 1;
    }
    auto game = json::parse(res->body);
    std::string gameId = game["gameId"];

    json revealBody = {{"row", 8}, {"col", 8}};
    res = cli.Post("/games/" + gameId + "/reveal",
                   revealBody.dump(), "application/json");
    if (!res || res->status != 200) {
        std::cerr << "First reveal failed" << std::endl;
        return 1;
    }
    auto state = json::parse(res->body);
    int moves = 1;

    static std::random_device rd;
    static std::mt19937 gen(rd());

    while (!state["gameOver"].get<bool>()) {
        std::uniform_real_distribution<double> chance(0.0, 1.0);
        if (chance(gen) < 0.2) {
            auto [fr, fc] = pickRandomCell(state["board"], -1);
            if (fr >= 0) {
                json flagBody = {{"row", fr}, {"col", fc}};
                auto flagRes = cli.Post("/games/" + gameId + "/flag",
                                        flagBody.dump(), "application/json");
                if (flagRes && flagRes->status == 200) {
                    state["board"] = json::parse(flagRes->body)["board"];
                }
                ++moves;
            }
        }

        auto [hr, hc] = pickRandomCell(state["board"], -1);
        if (hr < 0) break;

        json body = {{"row", hr}, {"col", hc}};
        res = cli.Post("/games/" + gameId + "/reveal",
                       body.dump(), "application/json");
        if (!res || res->status != 200) break;
        state = json::parse(res->body);
        ++moves;
    }

    std::filesystem::create_directories("/app/output");
    json result;
    result["gameId"] = gameId;
    result["outcome"] = state["won"].get<bool>() ? "won" : "lost";
    result["moves"] = moves;

    std::ofstream out("/app/output/demo_result.json");
    out << result.dump(2) << std::endl;

    return 0;
}

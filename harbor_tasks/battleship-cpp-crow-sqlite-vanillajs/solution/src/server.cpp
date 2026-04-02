#define CROW_MAIN
#include <crow.h>

#include "db.hpp"
#include "engine.hpp"
#include "types.hpp"

#include <chrono>
#include <cstdlib>
#include <random>
#include <string>

namespace {

void add_cors_headers(crow::response& response) {
    response.set_header("Access-Control-Allow-Origin", "*");
    response.set_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
    response.set_header("Access-Control-Allow-Headers", "Content-Type");
}

crow::response json_response(int status_code, crow::json::wvalue payload) {
    crow::response response(status_code);
    response.set_header("Content-Type", "application/json");
    add_cors_headers(response);
    response.write(payload.dump());
    return response;
}

crow::response json_error(int status_code, const std::string& message) {
    crow::json::wvalue body;
    body["error"] = message;
    return json_response(status_code, std::move(body));
}

std::string rand_str(int n) {
    static const char chars[] = "abcdefghijklmnopqrstuvwxyz0123456789";
    static thread_local std::mt19937 rng(
        static_cast<unsigned>(std::chrono::steady_clock::now().time_since_epoch().count()));
    std::string s(n, ' ');
    for (auto& c : s) c = chars[rng() % (sizeof(chars) - 1)];
    return s;
}

std::string make_player_id() {
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
    return "pl_" + std::to_string(ms) + "_" + rand_str(9);
}

int read_port() {
    const char* raw = std::getenv("PORT");
    if (!raw) return 5000;
    try { return std::stoi(raw); } catch (...) { return 5000; }
}

std::string side_for_player(const GameRecord& rec, const std::string& pid) {
    if (rec.player1_id == pid) return "p1";
    if (!rec.player2_id.empty() && rec.player2_id == pid) return "p2";
    return "";
}

std::string side_to_player(const GameRecord& rec, const std::string& side) {
    if (side == "p1") return rec.player1_id;
    if (side == "p2") return rec.player2_id;
    return "";
}

}  // namespace

int main() {
    init_db();

    crow::SimpleApp app;

    // --- OPTIONS handlers for CORS ---
    CROW_ROUTE(app, "/health").methods(crow::HTTPMethod::Options)([] {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/register").methods(crow::HTTPMethod::Options)([] {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/games").methods(crow::HTTPMethod::Options)([] {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/games/<string>").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/games/<string>/join").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/games/<string>/place").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/games/<string>/shots").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/games/<string>/history").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/scores").methods(crow::HTTPMethod::Options)([] {
        crow::response res(204); add_cors_headers(res); return res;
    });
    CROW_ROUTE(app, "/<path>").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response res(204); add_cors_headers(res); return res;
    });

    // --- GET /health ---
    CROW_ROUTE(app, "/health")([] {
        crow::json::wvalue body;
        body["status"] = "ok";
        return json_response(200, std::move(body));
    });

    // --- POST /register ---
    CROW_ROUTE(app, "/register").methods(crow::HTTPMethod::POST)([](const crow::request& req) {
        std::string name = "Player";
        try {
            auto body = crow::json::load(req.body);
            if (body && body.has("name") && body["name"].t() == crow::json::type::String) {
                std::string n = body["name"].s();
                if (!n.empty()) name = n;
            }
        } catch (...) {}
        auto pid = make_player_id();
        insert_player(pid, name);
        crow::json::wvalue resp;
        resp["playerId"] = pid;
        resp["name"] = name;
        return json_response(201, std::move(resp));
    });

    // --- POST /games ---
    CROW_ROUTE(app, "/games").methods(crow::HTTPMethod::POST)([](const crow::request& req) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || body["playerId"].t() != crow::json::type::String) {
            return json_error(400, "playerId required");
        }
        std::string player_id = body["playerId"].s();
        if (player_id.empty()) return json_error(400, "playerId required");

        insert_player(player_id, player_id);
        auto game_id = create_game();
        create_game_record(game_id, player_id);

        crow::json::wvalue resp;
        resp["gameId"] = game_id;
        resp["playerId"] = player_id;
        resp["status"] = "waiting";
        return json_response(201, std::move(resp));
    });

    // --- POST /games/<gameId>/join ---
    CROW_ROUTE(app, "/games/<string>/join").methods(crow::HTTPMethod::POST)(
        [](const crow::request& req, const std::string& game_id) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || body["playerId"].t() != crow::json::type::String) {
            return json_error(400, "playerId required");
        }
        std::string player_id = body["playerId"].s();
        if (player_id.empty()) return json_error(400, "playerId required");

        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game not found");
        if (!rec.player2_id.empty()) return json_error(400, "Game full");

        insert_player(player_id, player_id);
        join_game_record(game_id, player_id);

        crow::json::wvalue resp;
        resp["gameId"] = game_id;
        resp["status"] = "active";
        return json_response(200, std::move(resp));
    });

    // --- POST /games/<gameId>/place ---
    CROW_ROUTE(app, "/games/<string>/place").methods(crow::HTTPMethod::POST)(
        [](const crow::request& req, const std::string& game_id) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || !body.has("ships")) {
            return json_error(400, "playerId and ships required");
        }
        std::string player_id = body["playerId"].s();

        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game or player not found");
        auto side = side_for_player(rec, player_id);
        if (side.empty()) return json_error(404, "Game or player not found");

        std::vector<Placement> placements;
        auto& ships_arr = body["ships"];
        for (std::size_t i = 0; i < ships_arr.size(); ++i) {
            Placement p;
            p.row = ships_arr[i].has("row") ? static_cast<int>(ships_arr[i]["row"].i()) : 0;
            p.col = ships_arr[i].has("col") ? static_cast<int>(ships_arr[i]["col"].i()) : 0;
            p.length = ships_arr[i].has("length") ? static_cast<int>(ships_arr[i]["length"].i()) : 0;
            p.orientation = ships_arr[i].has("orientation") ? std::string(ships_arr[i]["orientation"].s()) : "horizontal";
            placements.push_back(p);
        }

        auto err = place_ships(game_id, side, placements);
        if (!err.empty()) return json_error(400, err);

        crow::json::wvalue resp;
        resp["ok"] = true;
        return json_response(200, std::move(resp));
    });

    // --- POST /games/<gameId>/shots ---
    CROW_ROUTE(app, "/games/<string>/shots").methods(crow::HTTPMethod::POST)(
        [](const crow::request& req, const std::string& game_id) {
        auto body = crow::json::load(req.body);
        if (!body || !body.has("playerId") || !body.has("row") || !body.has("col")) {
            return json_error(400, "playerId, row, col required");
        }
        std::string player_id = body["playerId"].s();
        int row = static_cast<int>(body["row"].i());
        int col = static_cast<int>(body["col"].i());

        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game or player not found");
        auto player_side = side_for_player(rec, player_id);
        if (player_side.empty()) return json_error(404, "Game or player not found");

        try {
            auto info = get_game_info(game_id);
            if (info.current_turn != player_side) {
                return json_error(400, "Not your turn");
            }
        } catch (...) {
            return json_error(404, "Game not found");
        }

        try {
            auto sr = fire_shot(game_id, row, col);
            record_shot(game_id, player_id, row, col, sr.result);

            crow::json::wvalue resp;
            resp["result"] = sr.result;
            resp["gameOver"] = sr.game_over;

            if (sr.game_over && sr.winner.has_value()) {
                auto winner_player_id = side_to_player(rec, sr.winner.value());
                resp["winner"] = winner_player_id;
                std::string loser_side = (sr.winner.value() == "p2") ? "p1" : "p2";
                auto loser_player_id = side_to_player(rec, loser_side);
                if (!winner_player_id.empty() && !loser_player_id.empty()) {
                    update_scores(winner_player_id, loser_player_id);
                }
                mark_finished(game_id);
            } else {
                resp["winner"] = nullptr;
            }
            return json_response(200, std::move(resp));
        } catch (const std::exception& e) {
            return json_error(400, e.what());
        }
    });

    // --- GET /games/<gameId>/history ---
    CROW_ROUTE(app, "/games/<string>/history")([](const std::string& game_id) {
        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game not found");
        auto history = get_history(game_id);

        crow::json::wvalue::list hist_arr;
        for (auto& h : history) {
            crow::json::wvalue entry;
            entry["shooterId"] = h.shooter_id;
            entry["row"] = h.row;
            entry["col"] = h.col;
            entry["result"] = h.result;
            hist_arr.push_back(std::move(entry));
        }
        crow::json::wvalue resp;
        resp["gameId"] = game_id;
        resp["history"] = std::move(hist_arr);
        return json_response(200, std::move(resp));
    });

    // --- GET /games/<gameId> ---
    CROW_ROUTE(app, "/games/<string>")([](const std::string& game_id) {
        auto rec = get_game_record(game_id);
        if (!rec.found) return json_error(404, "Game not found");

        std::string current_turn_player;
        try {
            auto info = get_game_info(game_id);
            current_turn_player = side_to_player(rec, info.current_turn);
        } catch (...) {}

        crow::json::wvalue resp;
        resp["gameId"] = rec.id;
        resp["status"] = rec.state;
        resp["player1Id"] = rec.player1_id;
        if (rec.player2_id.empty()) {
            resp["player2Id"] = nullptr;
        } else {
            resp["player2Id"] = rec.player2_id;
        }
        resp["currentTurn"] = current_turn_player;
        return json_response(200, std::move(resp));
    });

    // --- GET /scores ---
    CROW_ROUTE(app, "/scores")([] {
        auto scores = get_scores();
        crow::json::wvalue::list arr;
        for (auto& s : scores) {
            crow::json::wvalue entry;
            entry["playerId"] = s.player_id;
            entry["name"] = s.name;
            entry["wins"] = s.wins;
            entry["totalGames"] = s.total_games;
            arr.push_back(std::move(entry));
        }
        crow::json::wvalue resp;
        resp["scores"] = std::move(arr);
        return json_response(200, std::move(resp));
    });

    // --- Catch-all 404 ---
    CROW_ROUTE(app, "/")([] {
        return json_error(404, "Not found");
    });

    CROW_ROUTE(app, "/<path>")([](const std::string&) {
        return json_error(404, "Not found");
    });

    app.loglevel(crow::LogLevel::Warning);
    app.port(read_port()).bindaddr("0.0.0.0").multithreaded().run();
    return 0;
}

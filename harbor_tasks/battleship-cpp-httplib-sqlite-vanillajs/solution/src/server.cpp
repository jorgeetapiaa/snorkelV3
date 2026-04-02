#include <httplib.h>
#include <nlohmann/json.hpp>

#include "db.hpp"
#include "engine.hpp"
#include "types.hpp"

#include <chrono>
#include <cstdlib>
#include <iostream>
#include <random>
#include <string>

using json = nlohmann::json;

static void set_cors(httplib::Response& res) {
    res.set_header("Access-Control-Allow-Origin", "*");
    res.set_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
    res.set_header("Access-Control-Allow-Headers", "Content-Type");
}

static void json_ok(httplib::Response& res, int status, const json& body) {
    set_cors(res);
    res.status = status;
    res.set_content(body.dump(), "application/json");
}

static void json_err(httplib::Response& res, int status, const std::string& msg) {
    json body = {{"error", msg}};
    json_ok(res, status, body);
}

static std::string rand_str(int n) {
    static const char chars[] = "abcdefghijklmnopqrstuvwxyz0123456789";
    static thread_local std::mt19937 rng(
        static_cast<unsigned>(std::chrono::steady_clock::now().time_since_epoch().count()));
    std::string s(n, ' ');
    for (auto& c : s) c = chars[rng() % (sizeof(chars) - 1)];
    return s;
}

static std::string make_player_id() {
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
    return "pl_" + std::to_string(ms) + "_" + rand_str(9);
}

static std::string side_for_player(const GameRecord& rec, const std::string& pid) {
    if (rec.player1_id == pid) return "p1";
    if (!rec.player2_id.empty() && rec.player2_id == pid) return "p2";
    return "";
}

static std::string side_to_player(const GameRecord& rec, const std::string& side) {
    if (side == "p1") return rec.player1_id;
    if (side == "p2") return rec.player2_id;
    return "";
}

int main() {
    init_db();

    int port = 5000;
    const char* port_env = std::getenv("PORT");
    if (port_env) {
        try { port = std::stoi(port_env); } catch (...) {}
    }

    httplib::Server svr;

    svr.Options(R"(.*)", [](const httplib::Request&, httplib::Response& res) {
        set_cors(res);
        res.status = 204;
    });

    svr.Get("/health", [](const httplib::Request&, httplib::Response& res) {
        json_ok(res, 200, {{"status", "ok"}});
    });

    svr.Post("/register", [](const httplib::Request& req, httplib::Response& res) {
        std::string name = "Player";
        try {
            auto body = json::parse(req.body);
            if (body.contains("name") && body["name"].is_string() && !body["name"].get<std::string>().empty())
                name = body["name"].get<std::string>();
        } catch (...) {}
        auto pid = make_player_id();
        insert_player(pid, name);
        json_ok(res, 201, {{"playerId", pid}, {"name", name}});
    });

    svr.Post("/games", [](const httplib::Request& req, httplib::Response& res) {
        json body;
        try { body = json::parse(req.body); } catch (...) {
            json_err(res, 400, "playerId required"); return;
        }
        if (!body.contains("playerId") || !body["playerId"].is_string() || body["playerId"].get<std::string>().empty()) {
            json_err(res, 400, "playerId required"); return;
        }
        auto player_id = body["playerId"].get<std::string>();
        insert_player(player_id, player_id);
        auto game_id = create_game();
        create_game_record(game_id, player_id);
        json_ok(res, 201, {{"gameId", game_id}, {"playerId", player_id}, {"status", "waiting"}});
    });

    svr.Post(R"(/games/([^/]+)/join)", [](const httplib::Request& req, httplib::Response& res) {
        auto game_id = std::string(req.matches[1]);
        json body;
        try { body = json::parse(req.body); } catch (...) {
            json_err(res, 400, "playerId required"); return;
        }
        if (!body.contains("playerId") || !body["playerId"].is_string() || body["playerId"].get<std::string>().empty()) {
            json_err(res, 400, "playerId required"); return;
        }
        auto player_id = body["playerId"].get<std::string>();
        auto rec = get_game_record(game_id);
        if (!rec.found) { json_err(res, 404, "Game not found"); return; }
        if (!rec.player2_id.empty()) { json_err(res, 400, "Game full"); return; }
        insert_player(player_id, player_id);
        join_game_record(game_id, player_id);
        json_ok(res, 200, {{"gameId", game_id}, {"status", "active"}});
    });

    svr.Post(R"(/games/([^/]+)/place)", [](const httplib::Request& req, httplib::Response& res) {
        auto game_id = std::string(req.matches[1]);
        json body;
        try { body = json::parse(req.body); } catch (...) {
            json_err(res, 400, "playerId and ships required"); return;
        }
        if (!body.contains("playerId") || !body.contains("ships")) {
            json_err(res, 400, "playerId and ships required"); return;
        }
        auto player_id = body["playerId"].get<std::string>();
        auto rec = get_game_record(game_id);
        if (!rec.found) { json_err(res, 404, "Game or player not found"); return; }
        auto side = side_for_player(rec, player_id);
        if (side.empty()) { json_err(res, 404, "Game or player not found"); return; }

        std::vector<Placement> placements;
        for (auto& s : body["ships"]) {
            Placement p;
            p.row = s.value("row", 0);
            p.col = s.value("col", 0);
            p.length = s.value("length", 0);
            p.orientation = s.value("orientation", "horizontal");
            placements.push_back(p);
        }

        auto err = place_ships(game_id, side, placements);
        if (!err.empty()) { json_err(res, 400, err); return; }
        json_ok(res, 200, {{"ok", true}});
    });

    svr.Post(R"(/games/([^/]+)/shots)", [](const httplib::Request& req, httplib::Response& res) {
        auto game_id = std::string(req.matches[1]);
        json body;
        try { body = json::parse(req.body); } catch (...) {
            json_err(res, 400, "playerId, row, col required"); return;
        }
        if (!body.contains("playerId") || !body.contains("row") || !body.contains("col")) {
            json_err(res, 400, "playerId, row, col required"); return;
        }
        auto player_id = body["playerId"].get<std::string>();
        int row = body["row"].get<int>();
        int col = body["col"].get<int>();

        auto rec = get_game_record(game_id);
        if (!rec.found) { json_err(res, 404, "Game or player not found"); return; }
        auto player_side = side_for_player(rec, player_id);
        if (player_side.empty()) { json_err(res, 404, "Game or player not found"); return; }

        try {
            auto info = get_game_info(game_id);
            if (info.current_turn != player_side) {
                json_err(res, 400, "Not your turn"); return;
            }
        } catch (...) {
            json_err(res, 404, "Game not found"); return;
        }

        try {
            auto sr = fire_shot(game_id, row, col);
            record_shot(game_id, player_id, row, col, sr.result);

            json winner_val = nullptr;
            if (sr.game_over && sr.winner.has_value()) {
                auto winner_player_id = side_to_player(rec, sr.winner.value());
                winner_val = winner_player_id;
                std::string loser_side = (sr.winner.value() == "p2") ? "p1" : "p2";
                auto loser_player_id = side_to_player(rec, loser_side);
                if (!winner_player_id.empty() && !loser_player_id.empty()) {
                    update_scores(winner_player_id, loser_player_id);
                }
                mark_finished(game_id);
            }
            json_ok(res, 200, {{"result", sr.result}, {"gameOver", sr.game_over}, {"winner", winner_val}});
        } catch (const std::exception& e) {
            json_err(res, 400, e.what());
        }
    });

    svr.Get(R"(/games/([^/]+)/history)", [](const httplib::Request& req, httplib::Response& res) {
        auto game_id = std::string(req.matches[1]);
        auto rec = get_game_record(game_id);
        if (!rec.found) { json_err(res, 404, "Game not found"); return; }
        auto history = get_history(game_id);
        json hist_arr = json::array();
        for (auto& h : history) {
            hist_arr.push_back({{"shooterId", h.shooter_id}, {"row", h.row}, {"col", h.col}, {"result", h.result}});
        }
        json_ok(res, 200, {{"gameId", game_id}, {"history", hist_arr}});
    });

    svr.Get(R"(/games/([^/]+))", [](const httplib::Request& req, httplib::Response& res) {
        auto game_id = std::string(req.matches[1]);
        auto rec = get_game_record(game_id);
        if (!rec.found) { json_err(res, 404, "Game not found"); return; }
        std::string current_turn_player;
        try {
            auto info = get_game_info(game_id);
            current_turn_player = side_to_player(rec, info.current_turn);
        } catch (...) {}
        json_ok(res, 200, {
            {"gameId", rec.id},
            {"status", rec.state},
            {"player1Id", rec.player1_id},
            {"player2Id", rec.player2_id.empty() ? json(nullptr) : json(rec.player2_id)},
            {"currentTurn", current_turn_player}
        });
    });

    svr.Get("/scores", [](const httplib::Request&, httplib::Response& res) {
        auto scores = get_scores();
        json arr = json::array();
        for (auto& s : scores) {
            arr.push_back({{"playerId", s.player_id}, {"name", s.name}, {"wins", s.wins}, {"totalGames", s.total_games}});
        }
        json_ok(res, 200, {{"scores", arr}});
    });

    svr.set_error_handler([](const httplib::Request&, httplib::Response& res) {
        if (res.body.empty()) {
            json body = {{"error", "Not found"}};
            res.set_content(body.dump(), "application/json");
            set_cors(res);
        }
    });

    svr.listen("0.0.0.0", port);
    return 0;
}

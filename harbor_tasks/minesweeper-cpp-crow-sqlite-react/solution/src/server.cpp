#include "crow.h"
#include "nlohmann/json.hpp"
#include "engine.hpp"
#include "db.hpp"

#include <cstdlib>
#include <iostream>
#include <string>

using json = nlohmann::json;

struct CORSMiddleware {
    struct context {};

    void before_handle(crow::request& req, crow::response& res, context&) {
        res.set_header("Access-Control-Allow-Origin", "*");
        res.set_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
        res.set_header("Access-Control-Allow-Headers", "Content-Type");

        if (req.method == crow::HTTPMethod::OPTIONS) {
            res.code = 204;
            res.end();
        }
    }

    void after_handle(crow::request&, crow::response& res, context&) {
        res.set_header("Access-Control-Allow-Origin", "*");
        res.set_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
        res.set_header("Access-Control-Allow-Headers", "Content-Type");
    }
};

static crow::response make_json(int status, const json& j) {
    crow::response resp(status);
    resp.set_header("Content-Type", "application/json");
    resp.body = j.dump();
    return resp;
}

int main() {
    initDb();

    crow::App<CORSMiddleware> app;

    CROW_ROUTE(app, "/health").methods(crow::HTTPMethod::GET)
    ([]() {
        return make_json(200, {{"status", "ok"}});
    });

    CROW_ROUTE(app, "/games").methods(crow::HTTPMethod::POST)
    ([]() {
        auto& game = createGame();
        createGameRecord(game.id);
        return make_json(201, {{"gameId", game.id}});
    });

    CROW_ROUTE(app, "/games/<string>").methods(crow::HTTPMethod::GET)
    ([](const std::string& gameId) {
        auto* game = getGame(gameId);
        if (!game) return make_json(404, {{"error", "game not found"}});
        std::string state = game->won ? "won" : (game->lost ? "lost" : "active");
        return make_json(200, {
            {"gameId", game->id},
            {"state", state},
            {"gameOver", game->gameOver},
            {"won", game->won},
            {"lost", game->lost}
        });
    });

    CROW_ROUTE(app, "/games/<string>/board").methods(crow::HTTPMethod::GET)
    ([](const std::string& gameId) {
        auto* game = getGame(gameId);
        if (!game) return make_json(404, {{"error", "game not found"}});
        return make_json(200, {{"board", getVisibleBoard(*game)}});
    });

    CROW_ROUTE(app, "/games/<string>/reveal").methods(crow::HTTPMethod::POST)
    ([](const crow::request& req, const std::string& gameId) {
        auto* game = getGame(gameId);
        if (!game) return make_json(404, {{"error", "game not found"}});

        auto body = json::parse(req.body, nullptr, false);
        if (body.is_discarded() || !body.contains("row") || !body.contains("col")
            || !body["row"].is_number_integer() || !body["col"].is_number_integer()) {
            return make_json(400, {{"error", "invalid input"}});
        }
        int row = body["row"].get<int>();
        int col = body["col"].get<int>();

        try {
            revealCell(*game, row, col);
        } catch (const std::exception& e) {
            return make_json(400, {{"error", std::string(e.what())}});
        }

        if (game->gameOver) {
            updateGameState(game->id, game->won ? "won" : "lost");
        }

        return make_json(200, {
            {"board", getVisibleBoard(*game)},
            {"gameOver", game->gameOver},
            {"won", game->won},
            {"lost", game->lost}
        });
    });

    CROW_ROUTE(app, "/games/<string>/flag").methods(crow::HTTPMethod::POST)
    ([](const crow::request& req, const std::string& gameId) {
        auto* game = getGame(gameId);
        if (!game) return make_json(404, {{"error", "game not found"}});

        auto body = json::parse(req.body, nullptr, false);
        if (body.is_discarded() || !body.contains("row") || !body.contains("col")
            || !body["row"].is_number_integer() || !body["col"].is_number_integer()) {
            return make_json(400, {{"error", "invalid input"}});
        }
        int row = body["row"].get<int>();
        int col = body["col"].get<int>();

        try {
            toggleFlag(*game, row, col);
        } catch (const std::exception& e) {
            return make_json(400, {{"error", std::string(e.what())}});
        }

        return make_json(200, {{"board", getVisibleBoard(*game)}});
    });

    CROW_CATCHALL_ROUTE(app)
    ([]() {
        return make_json(404, {{"error", "Not found"}});
    });

    const char* port_env = std::getenv("PORT");
    int port = port_env ? std::atoi(port_env) : 5000;
    app.bindaddr("0.0.0.0").port(port).loglevel(crow::LogLevel::Warning).run();

    return 0;
}

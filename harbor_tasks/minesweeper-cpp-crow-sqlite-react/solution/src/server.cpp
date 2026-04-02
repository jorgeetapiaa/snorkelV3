#define CROW_MAIN
#include <crow.h>

#include "src/db.hpp"
#include "src/engine.hpp"

#include <cstdlib>
#include <mutex>
#include <string>
#include <unordered_map>

namespace {

using minesweeper::Game;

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

int read_port() {
    const char* raw_port = std::getenv("PORT");
    if (raw_port == nullptr) {
        return 5000;
    }

    try {
        return std::stoi(raw_port);
    } catch (...) {
        return 5000;
    }
}

std::string current_state(const Game& game) {
    if (game.won) {
        return "won";
    }
    if (game.lost) {
        return "lost";
    }
    return "active";
}

crow::json::wvalue board_payload(const std::vector<std::vector<int>>& board) {
    crow::json::wvalue payload;
    for (std::size_t row = 0; row < board.size(); row += 1) {
        for (std::size_t col = 0; col < board[row].size(); col += 1) {
            payload[row][col] = board[row][col];
        }
    }
    return payload;
}

bool parse_coordinates(const crow::request& req, int& row, int& col) {
    const auto body = crow::json::load(req.body);
    if (!body || !body.has("row") || !body.has("col")) {
        return false;
    }
    if (body["row"].t() != crow::json::type::Number || body["col"].t() != crow::json::type::Number) {
        return false;
    }
    row = body["row"].i();
    col = body["col"].i();
    return true;
}

}  // namespace

int main() {
    minesweeper::init_db();

    crow::SimpleApp app;
    std::unordered_map<std::string, Game> games;
    std::mutex games_mutex;

    CROW_ROUTE(app, "/health")([] {
        crow::json::wvalue body;
        body["status"] = "ok";
        return json_response(200, std::move(body));
    });

    CROW_ROUTE(app, "/").methods(crow::HTTPMethod::Options)([] {
        crow::response response(204);
        add_cors_headers(response);
        return response;
    });

    CROW_ROUTE(app, "/games").methods(crow::HTTPMethod::Options)([] {
        crow::response response(204);
        add_cors_headers(response);
        return response;
    });

    CROW_ROUTE(app, "/games/<string>").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response response(204);
        add_cors_headers(response);
        return response;
    });

    CROW_ROUTE(app, "/games/<string>/board").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response response(204);
        add_cors_headers(response);
        return response;
    });

    CROW_ROUTE(app, "/games/<string>/reveal").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response response(204);
        add_cors_headers(response);
        return response;
    });

    CROW_ROUTE(app, "/games/<string>/flag").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response response(204);
        add_cors_headers(response);
        return response;
    });

    CROW_ROUTE(app, "/<path>").methods(crow::HTTPMethod::Options)([](const std::string&) {
        crow::response response(204);
        add_cors_headers(response);
        return response;
    });

    CROW_ROUTE(app, "/games").methods(crow::HTTPMethod::POST)(
        [&games, &games_mutex] {
            try {
                auto game = minesweeper::create_game();
                minesweeper::create_game_record(game.id);
                const std::string game_id = game.id;
                {
                    std::lock_guard<std::mutex> lock(games_mutex);
                    games.emplace(game_id, std::move(game));
                }
                crow::json::wvalue body;
                body["gameId"] = game_id;
                return json_response(201, std::move(body));
            } catch (const std::exception& error) {
                return json_error(500, error.what());
            }
        }
    );

    CROW_ROUTE(app, "/games/<string>")(
        [&games, &games_mutex](const std::string& game_id) {
            std::lock_guard<std::mutex> lock(games_mutex);
            const auto iterator = games.find(game_id);
            if (iterator != games.end()) {
                const auto& game = iterator->second;
                crow::json::wvalue body;
                body["gameId"] = game.id;
                body["state"] = current_state(game);
                body["gameOver"] = game.game_over;
                body["won"] = game.won;
                body["lost"] = game.lost;
                return json_response(200, std::move(body));
            }

            auto record = minesweeper::find_game_record(game_id);
            if (!record.has_value()) {
                return json_error(404, "game not found");
            }

            bool is_won = record->second == "won";
            bool is_lost = record->second == "lost";
            crow::json::wvalue body;
            body["gameId"] = record->first;
            body["state"] = record->second;
            body["gameOver"] = is_won || is_lost;
            body["won"] = is_won;
            body["lost"] = is_lost;
            return json_response(200, std::move(body));
        }
    );

    CROW_ROUTE(app, "/games/<string>/board")(
        [&games, &games_mutex](const std::string& game_id) {
            std::lock_guard<std::mutex> lock(games_mutex);
            const auto iterator = games.find(game_id);
            if (iterator == games.end()) {
                return json_error(404, "game not found");
            }

            crow::json::wvalue body;
            body["board"] = board_payload(minesweeper::get_visible_board(iterator->second));
            return json_response(200, std::move(body));
        }
    );

    CROW_ROUTE(app, "/games/<string>/reveal").methods(crow::HTTPMethod::POST)(
        [&games, &games_mutex](const crow::request& req, const std::string& game_id) {
            int row = 0;
            int col = 0;
            if (!parse_coordinates(req, row, col)) {
                return json_error(400, "invalid input");
            }

            std::lock_guard<std::mutex> lock(games_mutex);
            const auto iterator = games.find(game_id);
            if (iterator == games.end()) {
                return json_error(404, "game not found");
            }

            try {
                auto& game = iterator->second;
                minesweeper::reveal_cell(game, row, col);
                if (game.game_over) {
                    minesweeper::update_game_state(game.id, current_state(game));
                }

                crow::json::wvalue body;
                body["board"] = board_payload(minesweeper::get_visible_board(game));
                body["gameOver"] = game.game_over;
                body["won"] = game.won;
                body["lost"] = game.lost;
                return json_response(200, std::move(body));
            } catch (const std::exception& error) {
                return json_error(400, error.what());
            }
        }
    );

    CROW_ROUTE(app, "/games/<string>/flag").methods(crow::HTTPMethod::POST)(
        [&games, &games_mutex](const crow::request& req, const std::string& game_id) {
            int row = 0;
            int col = 0;
            if (!parse_coordinates(req, row, col)) {
                return json_error(400, "invalid input");
            }

            std::lock_guard<std::mutex> lock(games_mutex);
            const auto iterator = games.find(game_id);
            if (iterator == games.end()) {
                return json_error(404, "game not found");
            }

            try {
                auto& game = iterator->second;
                minesweeper::toggle_flag(game, row, col);
                crow::json::wvalue body;
                body["board"] = board_payload(minesweeper::get_visible_board(game));
                return json_response(200, std::move(body));
            } catch (const std::exception& error) {
                return json_error(400, error.what());
            }
        }
    );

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

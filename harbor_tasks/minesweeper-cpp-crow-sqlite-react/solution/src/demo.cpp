#include <crow.h>
#include <curl/curl.h>

#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {

struct HttpResult {
    long status_code = 0;
    std::string body;
};

struct RevealState {
    std::vector<std::vector<int>> board;
    bool game_over = false;
    bool won = false;
    bool lost = false;
};

size_t write_callback(char* ptr, size_t size, size_t nmemb, void* userdata) {
    auto* output = static_cast<std::string*>(userdata);
    output->append(ptr, size * nmemb);
    return size * nmemb;
}

std::string api_base_url() {
    const char* raw = std::getenv("API_BASE_URL");
    if (raw == nullptr || std::string(raw).empty()) {
        return "http://127.0.0.1:5000";
    }
    return raw;
}

HttpResult request_json(
    const std::string& method,
    const std::string& path,
    const std::string& body = ""
) {
    CURL* curl = curl_easy_init();
    if (curl == nullptr) {
        throw std::runtime_error("failed to initialize curl");
    }

    std::string response_body;
    curl_easy_setopt(curl, CURLOPT_URL, (api_base_url() + path).c_str());
    curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_callback);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &response_body);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 15L);

    struct curl_slist* headers = nullptr;
    if (method == "POST") {
        curl_easy_setopt(curl, CURLOPT_POST, 1L);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, body.c_str());
        headers = curl_slist_append(headers, "Content-Type: application/json");
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    }

    const CURLcode curl_result = curl_easy_perform(curl);
    if (headers != nullptr) {
        curl_slist_free_all(headers);
    }
    if (curl_result != CURLE_OK) {
        const std::string message = curl_easy_strerror(curl_result);
        curl_easy_cleanup(curl);
        throw std::runtime_error("http request failed: " + message);
    }

    long status_code = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &status_code);
    curl_easy_cleanup(curl);
    return {status_code, response_body};
}

crow::json::rvalue require_json_ok(const HttpResult& result, const std::string& path) {
    const auto json = crow::json::load(result.body);
    if (!json) {
        throw std::runtime_error("invalid json from " + path);
    }
    if (result.status_code < 200 || result.status_code >= 300) {
        throw std::runtime_error(
            "API " + path + " failed with " + std::to_string(result.status_code) + ": " + result.body
        );
    }
    return json;
}

std::vector<std::vector<int>> parse_board(const crow::json::rvalue& board_json) {
    std::vector<std::vector<int>> board;
    for (std::size_t row_index = 0; row_index < board_json.size(); row_index += 1) {
        const auto& row = board_json[row_index];
        std::vector<int> values;
        for (std::size_t col_index = 0; col_index < row.size(); col_index += 1) {
            values.push_back(row[col_index].i());
        }
        board.push_back(std::move(values));
    }
    return board;
}

RevealState parse_reveal_state(const crow::json::rvalue& json) {
    RevealState state;
    state.board = parse_board(json["board"]);
    state.game_over = json["gameOver"].b();
    state.won = json["won"].b();
    state.lost = json["lost"].b();
    return state;
}

std::mt19937& rng() {
    static std::mt19937 generator(std::random_device{}());
    return generator;
}

std::pair<int, int> pick_random_cell(const std::vector<std::vector<int>>& board, int value) {
    std::vector<std::pair<int, int>> cells;
    for (int row = 0; row < static_cast<int>(board.size()); row += 1) {
        for (int col = 0; col < static_cast<int>(board[row].size()); col += 1) {
            if (board[row][col] == value) {
                cells.emplace_back(row, col);
            }
        }
    }

    if (cells.empty()) {
        return {-1, -1};
    }

    std::uniform_int_distribution<std::size_t> distribution(0, cells.size() - 1);
    return cells[distribution(rng())];
}

std::string move_payload(int row, int col) {
    return "{\"row\":" + std::to_string(row) + ",\"col\":" + std::to_string(col) + "}";
}

void write_demo_result(const std::string& game_id, const std::string& outcome, int moves) {
    std::filesystem::create_directories("/app/output");
    std::ofstream output("/app/output/demo_result.json");
    output
        << "{\n"
        << "  \"gameId\": \"" << game_id << "\",\n"
        << "  \"outcome\": \"" << outcome << "\",\n"
        << "  \"moves\": " << moves << "\n"
        << "}\n";
}

}  // namespace

int main() {
    curl_global_init(CURL_GLOBAL_DEFAULT);

    try {
        const auto created = require_json_ok(request_json("POST", "/games"), "/games");
        const std::string game_id = created["gameId"].s();

        auto state = parse_reveal_state(
            require_json_ok(
                request_json("POST", "/games/" + game_id + "/reveal", move_payload(8, 8)),
                "/games/" + game_id + "/reveal"
            )
        );
        int moves = 1;

        std::uniform_real_distribution<double> probability(0.0, 1.0);
        while (!state.game_over) {
            auto board = state.board;
            if (probability(rng()) < 0.2) {
                const auto [flag_row, flag_col] = pick_random_cell(board, -1);
                if (flag_row != -1) {
                    const auto flag_json = require_json_ok(
                        request_json(
                            "POST",
                            "/games/" + game_id + "/flag",
                            move_payload(flag_row, flag_col)
                        ),
                        "/games/" + game_id + "/flag"
                    );
                    board = parse_board(flag_json["board"]);
                    state.board = board;
                    moves += 1;
                }
            }

            const auto [row, col] = pick_random_cell(board, -1);
            if (row == -1) {
                break;
            }

            state = parse_reveal_state(
                require_json_ok(
                    request_json(
                        "POST",
                        "/games/" + game_id + "/reveal",
                        move_payload(row, col)
                    ),
                    "/games/" + game_id + "/reveal"
                )
            );
            moves += 1;
        }

        write_demo_result(game_id, state.won ? "won" : "lost", moves);
        curl_global_cleanup();
        return 0;
    } catch (const std::exception& error) {
        curl_global_cleanup();
        std::cerr << error.what() << '\n';
        return 1;
    }
}

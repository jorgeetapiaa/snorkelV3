#include "src/engine.hpp"

#include <array>
#include <queue>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>

namespace minesweeper {
namespace {

std::mt19937& rng() {
    static std::mt19937 generator(std::random_device{}());
    return generator;
}

bool in_bounds(int row, int col) {
    return row >= 0 && row < BOARD_SIZE && col >= 0 && col < BOARD_SIZE;
}

std::vector<std::pair<int, int>> neighbors(int row, int col) {
    std::vector<std::pair<int, int>> result;
    for (int dr = -1; dr <= 1; dr += 1) {
        for (int dc = -1; dc <= 1; dc += 1) {
            if (dr == 0 && dc == 0) {
                continue;
            }
            const int next_row = row + dr;
            const int next_col = col + dc;
            if (in_bounds(next_row, next_col)) {
                result.emplace_back(next_row, next_col);
            }
        }
    }
    return result;
}

std::vector<std::vector<Cell>> create_empty_board() {
    return std::vector<std::vector<Cell>>(
        BOARD_SIZE,
        std::vector<Cell>(BOARD_SIZE)
    );
}

void place_mines(std::vector<std::vector<Cell>>& board) {
    std::uniform_int_distribution<int> distribution(0, BOARD_SIZE - 1);
    int placed = 0;
    while (placed < MINE_COUNT) {
        const int row = distribution(rng());
        const int col = distribution(rng());
        if (board[row][col].mine) {
            continue;
        }
        board[row][col].mine = true;
        placed += 1;
    }
}

void compute_adjacency(std::vector<std::vector<Cell>>& board) {
    for (int row = 0; row < BOARD_SIZE; row += 1) {
        for (int col = 0; col < BOARD_SIZE; col += 1) {
            if (board[row][col].mine) {
                board[row][col].adjacent = -1;
                continue;
            }
            int count = 0;
            for (const auto& [next_row, next_col] : neighbors(row, col)) {
                if (board[next_row][next_col].mine) {
                    count += 1;
                }
            }
            board[row][col].adjacent = count;
        }
    }
}

std::vector<std::vector<Cell>> generate_board() {
    auto board = create_empty_board();
    place_mines(board);
    compute_adjacency(board);
    return board;
}

std::string random_hex_id() {
    std::uniform_int_distribution<int> distribution(0, 15);
    std::ostringstream buffer;
    for (int index = 0; index < 32; index += 1) {
        buffer << std::hex << distribution(rng());
    }
    return buffer.str();
}

void reveal_cascade(Game& game, int start_row, int start_col) {
    std::queue<std::pair<int, int>> pending;
    std::array<std::array<bool, BOARD_SIZE>, BOARD_SIZE> seen{};
    pending.emplace(start_row, start_col);

    while (!pending.empty()) {
        const auto [row, col] = pending.front();
        pending.pop();
        if (seen[row][col]) {
            continue;
        }
        seen[row][col] = true;

        auto& cell = game.board[row][col];
        if (cell.flagged || cell.revealed) {
            continue;
        }
        cell.revealed = true;
        if (cell.mine || cell.adjacent != 0) {
            continue;
        }

        for (const auto& [next_row, next_col] : neighbors(row, col)) {
            const auto& next = game.board[next_row][next_col];
            if (!next.revealed && !next.flagged) {
                pending.emplace(next_row, next_col);
            }
        }
    }
}

bool check_win(const Game& game) {
    for (const auto& row : game.board) {
        for (const auto& cell : row) {
            if (!cell.mine && !cell.revealed) {
                return false;
            }
        }
    }
    return true;
}

}  // namespace

Game create_game() {
    Game game;
    game.id = random_hex_id();
    game.board = generate_board();
    return game;
}

std::vector<std::vector<int>> get_visible_board(const Game& game) {
    std::vector<std::vector<int>> visible(
        BOARD_SIZE,
        std::vector<int>(BOARD_SIZE, -1)
    );
    for (int row = 0; row < BOARD_SIZE; row += 1) {
        for (int col = 0; col < BOARD_SIZE; col += 1) {
            const auto& cell = game.board[row][col];
            if (cell.flagged) {
                visible[row][col] = -2;
            } else if (!cell.revealed) {
                visible[row][col] = -1;
            } else {
                visible[row][col] = cell.adjacent < 0 ? 0 : cell.adjacent;
            }
        }
    }
    return visible;
}

void reveal_cell(Game& game, int row, int col) {
    if (!in_bounds(row, col)) {
        throw std::runtime_error("out of bounds");
    }
    if (game.game_over) {
        throw std::runtime_error("game already over");
    }

    auto& current = game.board[row][col];
    if (current.revealed) {
        throw std::runtime_error("cell already revealed");
    }
    if (current.flagged) {
        throw std::runtime_error("cannot reveal flagged cell");
    }

    if (!game.first_reveal_done) {
        game.first_reveal_done = true;
        while (game.board[row][col].mine) {
            game.board = generate_board();
        }
    }

    auto& target = game.board[row][col];
    if (target.mine) {
        target.revealed = true;
        game.game_over = true;
        game.lost = true;
        return;
    }

    reveal_cascade(game, row, col);
    if (check_win(game)) {
        game.game_over = true;
        game.won = true;
    }
}

void toggle_flag(Game& game, int row, int col) {
    if (!in_bounds(row, col)) {
        throw std::runtime_error("out of bounds");
    }
    if (game.game_over) {
        throw std::runtime_error("game already over");
    }

    auto& cell = game.board[row][col];
    if (cell.revealed) {
        throw std::runtime_error("cannot flag revealed cell");
    }
    cell.flagged = !cell.flagged;
}

}  // namespace minesweeper

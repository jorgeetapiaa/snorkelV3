#include "engine.hpp"

#include <algorithm>
#include <queue>
#include <random>
#include <set>
#include <stdexcept>
#include <unordered_map>

static std::unordered_map<std::string, Game> games;

static std::string generateUuid() {
    static std::random_device rd;
    static std::mt19937 gen(rd());
    static std::uniform_int_distribution<int> dis(0, 15);
    static const char hex[] = "0123456789abcdef";

    std::string uuid;
    uuid.reserve(36);
    for (int i = 0; i < 32; ++i) {
        if (i == 8 || i == 12 || i == 16 || i == 20) uuid += '-';
        uuid += hex[dis(gen)];
    }
    return uuid;
}

static bool inBounds(int row, int col) {
    return row >= 0 && row < BOARD_SIZE && col >= 0 && col < BOARD_SIZE;
}

static std::vector<std::pair<int, int>> neighbors(int row, int col) {
    std::vector<std::pair<int, int>> out;
    for (int dr = -1; dr <= 1; ++dr) {
        for (int dc = -1; dc <= 1; ++dc) {
            if (dr == 0 && dc == 0) continue;
            int nr = row + dr, nc = col + dc;
            if (inBounds(nr, nc)) out.push_back({nr, nc});
        }
    }
    return out;
}

static std::vector<std::vector<Cell>> createEmptyBoard() {
    return std::vector<std::vector<Cell>>(BOARD_SIZE, std::vector<Cell>(BOARD_SIZE));
}

static void placeMines(std::vector<std::vector<Cell>>& board) {
    static std::random_device rd;
    static std::mt19937 gen(rd());
    std::uniform_int_distribution<int> dist(0, BOARD_SIZE - 1);

    int placed = 0;
    while (placed < MINE_COUNT) {
        int row = dist(gen);
        int col = dist(gen);
        if (board[row][col].mine) continue;
        board[row][col].mine = true;
        ++placed;
    }
}

static void computeAdjacency(std::vector<std::vector<Cell>>& board) {
    for (int row = 0; row < BOARD_SIZE; ++row) {
        for (int col = 0; col < BOARD_SIZE; ++col) {
            if (board[row][col].mine) {
                board[row][col].adjacent = -1;
                continue;
            }
            int count = 0;
            for (auto [nr, nc] : neighbors(row, col)) {
                if (board[nr][nc].mine) ++count;
            }
            board[row][col].adjacent = count;
        }
    }
}

static std::vector<std::vector<Cell>> generateBoard() {
    auto board = createEmptyBoard();
    placeMines(board);
    computeAdjacency(board);
    return board;
}

static void revealCascade(Game& game, int startRow, int startCol) {
    std::queue<std::pair<int, int>> q;
    std::set<std::pair<int, int>> seen;
    q.push({startRow, startCol});

    while (!q.empty()) {
        auto [row, col] = q.front();
        q.pop();
        if (seen.count({row, col})) continue;
        seen.insert({row, col});

        auto& cell = game.board[row][col];
        if (cell.flagged || cell.revealed) continue;
        cell.revealed = true;

        if (cell.adjacent != 0 || cell.mine) continue;
        for (auto [nr, nc] : neighbors(row, col)) {
            auto& next = game.board[nr][nc];
            if (!next.revealed && !next.flagged) {
                q.push({nr, nc});
            }
        }
    }
}

static bool checkWin(const Game& game) {
    for (int row = 0; row < BOARD_SIZE; ++row) {
        for (int col = 0; col < BOARD_SIZE; ++col) {
            const auto& cell = game.board[row][col];
            if (!cell.mine && !cell.revealed) return false;
        }
    }
    return true;
}

Game& createGame() {
    std::string id = generateUuid();
    Game game;
    game.id = id;
    game.board = generateBoard();
    games[id] = std::move(game);
    return games[id];
}

Game* getGame(const std::string& gameId) {
    auto it = games.find(gameId);
    if (it == games.end()) return nullptr;
    return &it->second;
}

std::vector<std::vector<int>> getVisibleBoard(const Game& game) {
    std::vector<std::vector<int>> visible(BOARD_SIZE, std::vector<int>(BOARD_SIZE));
    for (int row = 0; row < BOARD_SIZE; ++row) {
        for (int col = 0; col < BOARD_SIZE; ++col) {
            const auto& cell = game.board[row][col];
            if (cell.flagged) visible[row][col] = -2;
            else if (!cell.revealed) visible[row][col] = -1;
            else visible[row][col] = std::max(0, cell.adjacent);
        }
    }
    return visible;
}

void revealCell(Game& game, int row, int col) {
    if (!inBounds(row, col)) throw std::runtime_error("out of bounds");
    if (game.gameOver) throw std::runtime_error("game already over");
    auto& cell = game.board[row][col];
    if (cell.revealed) throw std::runtime_error("cell already revealed");
    if (cell.flagged) throw std::runtime_error("cannot reveal flagged cell");

    if (!game.firstRevealDone) {
        game.firstRevealDone = true;
        while (game.board[row][col].mine) {
            game.board = generateBoard();
        }
    }

    auto& target = game.board[row][col];
    if (target.mine) {
        target.revealed = true;
        game.gameOver = true;
        game.lost = true;
        return;
    }

    revealCascade(game, row, col);
    if (checkWin(game)) {
        game.gameOver = true;
        game.won = true;
    }
}

void toggleFlag(Game& game, int row, int col) {
    if (!inBounds(row, col)) throw std::runtime_error("out of bounds");
    if (game.gameOver) throw std::runtime_error("game already over");
    auto& cell = game.board[row][col];
    if (cell.revealed) throw std::runtime_error("cannot flag revealed cell");
    cell.flagged = !cell.flagged;
}

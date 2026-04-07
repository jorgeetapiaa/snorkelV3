from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Optional

BOARD_SIZE = 16
MINE_COUNT = 40


@dataclass
class Cell:
    mine: bool = False
    revealed: bool = False
    flagged: bool = False
    adjacent: int = 0


@dataclass
class Game:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    board: list[list[Cell]] = field(default_factory=list)
    game_over: bool = False
    won: bool = False
    lost: bool = False
    first_reveal_done: bool = False


_games: dict[str, Game] = {}


def _in_bounds(row: int, col: int) -> bool:
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


def _neighbors(row: int, col: int) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = row + dr, col + dc
            if _in_bounds(nr, nc):
                out.append((nr, nc))
    return out


def _create_empty_board() -> list[list[Cell]]:
    return [[Cell() for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def _place_mines(board: list[list[Cell]]) -> None:
    import random

    placed = 0
    while placed < MINE_COUNT:
        row = random.randint(0, BOARD_SIZE - 1)
        col = random.randint(0, BOARD_SIZE - 1)
        if board[row][col].mine:
            continue
        board[row][col].mine = True
        placed += 1


def _compute_adjacency(board: list[list[Cell]]) -> None:
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if board[row][col].mine:
                board[row][col].adjacent = -1
                continue
            count = sum(1 for nr, nc in _neighbors(row, col) if board[nr][nc].mine)
            board[row][col].adjacent = count


def _generate_board() -> list[list[Cell]]:
    board = _create_empty_board()
    _place_mines(board)
    _compute_adjacency(board)
    return board


def _reveal_cascade(game: Game, start_row: int, start_col: int) -> None:
    queue: list[tuple[int, int]] = [(start_row, start_col)]
    seen: set[tuple[int, int]] = set()

    while queue:
        row, col = queue.pop(0)
        key = (row, col)
        if key in seen:
            continue
        seen.add(key)

        cell = game.board[row][col]
        if cell.flagged or cell.revealed:
            continue
        cell.revealed = True

        if cell.adjacent != 0 or cell.mine:
            continue
        for nr, nc in _neighbors(row, col):
            nxt = game.board[nr][nc]
            if not nxt.revealed and not nxt.flagged:
                queue.append((nr, nc))


def _check_win(game: Game) -> bool:
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            cell = game.board[row][col]
            if not cell.mine and not cell.revealed:
                return False
    return True


def create_game() -> Game:
    game = Game(board=_generate_board())
    _games[game.id] = game
    return game


def get_game(game_id: str) -> Optional[Game]:
    return _games.get(game_id)


def get_visible_board(game: Game) -> list[list[int]]:
    result: list[list[int]] = []
    for row in game.board:
        result_row: list[int] = []
        for cell in row:
            if cell.flagged:
                result_row.append(-2)
            elif not cell.revealed:
                result_row.append(-1)
            else:
                result_row.append(max(0, cell.adjacent))
        result.append(result_row)
    return result


def reveal_cell(game: Game, row: int, col: int) -> None:
    if not _in_bounds(row, col):
        raise ValueError("out of bounds")
    if game.game_over:
        raise ValueError("game already over")
    cell = game.board[row][col]
    if cell.revealed:
        raise ValueError("cell already revealed")
    if cell.flagged:
        raise ValueError("cannot reveal flagged cell")

    if not game.first_reveal_done:
        game.first_reveal_done = True
        while game.board[row][col].mine:
            game.board = _generate_board()

    target = game.board[row][col]
    if target.mine:
        target.revealed = True
        game.game_over = True
        game.lost = True
        return

    _reveal_cascade(game, row, col)
    if _check_win(game):
        game.game_over = True
        game.won = True


def toggle_flag(game: Game, row: int, col: int) -> None:
    if not _in_bounds(row, col):
        raise ValueError("out of bounds")
    if game.game_over:
        raise ValueError("game already over")
    cell = game.board[row][col]
    if cell.revealed:
        raise ValueError("cannot flag revealed cell")
    cell.flagged = not cell.flagged

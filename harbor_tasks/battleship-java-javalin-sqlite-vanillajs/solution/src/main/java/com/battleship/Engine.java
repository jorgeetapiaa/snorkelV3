package com.battleship;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ThreadLocalRandom;

/** In-memory game engine; {@code placeShips} side parameter is {@code p1} or {@code p2}. */
public final class Engine {

    private static final ConcurrentHashMap<String, Game> games = new ConcurrentHashMap<>();

    private Engine() {}

    public static String createGame() {
        String id = randomGameId();
        games.put(id, new Game(id));
        return id;
    }

    public static boolean gameExists(String gameId) {
        return games.containsKey(gameId);
    }

    private static Game getGame(String gameId) {
        return games.get(gameId);
    }

    /**
     * @param side "p1" or "p2" (matches C++ {@code place_ships} second argument)
     */
    public static String placeShips(String gameId, String side, List<Types.Placement> placements) {
        Game g = getGame(gameId);
        if (g == null) {
            return "Game not found";
        }
        synchronized (g) {
            if (placements.size() != Types.FLEET.size()) {
                return "Invalid fleet";
            }
            for (int i = 0; i < Types.FLEET.size(); i++) {
                if (placements.get(i).length() != Types.FLEET.get(i)) {
                    return "Invalid fleet lengths";
                }
            }

            int[][] board = new int[Types.BOARD_SIZE][Types.BOARD_SIZE];
            List<List<Game.Cell>> shipCells = new ArrayList<>();

            for (int idx = 0; idx < placements.size(); idx++) {
                Types.Placement p = placements.get(idx);
                String orient =
                        p.orientation() == null || p.orientation().isEmpty() ? "horizontal" : p.orientation();
                if (!"horizontal".equals(orient) && !"vertical".equals(orient)) {
                    return "Invalid orientation";
                }

                List<Game.Cell> flat = new ArrayList<>();
                for (int i = 0; i < p.length(); i++) {
                    int r = "horizontal".equals(orient) ? p.row() : p.row() + i;
                    int c = "horizontal".equals(orient) ? p.col() + i : p.col();
                    if (!inBounds(r, c)) {
                        return "Out of bounds";
                    }
                    if (board[r][c] != 0) {
                        return "Overlap";
                    }
                    board[r][c] = idx + 1;
                    flat.add(new Game.Cell(r, c));
                }
                shipCells.add(flat);
            }

            for (List<Game.Cell> sc : shipCells) {
                for (Game.Cell cell : sc) {
                    for (int dr = -1; dr <= 1; dr++) {
                        for (int dc = -1; dc <= 1; dc++) {
                            if (dr == 0 && dc == 0) {
                                continue;
                            }
                            int nr = cell.r() + dr;
                            int nc = cell.c() + dc;
                            if (!inBounds(nr, nc)) {
                                continue;
                            }
                            if (board[nr][nc] == 0) {
                                continue;
                            }
                            boolean inThisShip = false;
                            for (Game.Cell s : sc) {
                                if (s.r() == nr && s.c() == nc) {
                                    inThisShip = true;
                                    break;
                                }
                            }
                            if (!inThisShip) {
                                return "Ships cannot touch";
                            }
                        }
                    }
                }
            }

            boolean found = false;
            for (String s : g.sides) {
                if (s.equals(side)) {
                    found = true;
                    break;
                }
            }
            if (!found) {
                if (g.sides.size() >= 2) {
                    return "Game full";
                }
                g.sides.add(side);
                if (g.sides.size() == 2) {
                    g.currentTurn = g.sides.get(0);
                }
            }
            g.boards.put(side, board);
            g.ships.put(side, shipCells);
            return "";
        }
    }

    public static Types.ShotResult fireShot(String gameId, int row, int col) throws Exception {
        Game g = getGame(gameId);
        if (g == null) {
            throw new Exception("Game not found");
        }
        synchronized (g) {
            if (g.gameOver) {
                throw new Exception("Game already finished");
            }
            if (!inBounds(row, col)) {
                throw new Exception("Out of bounds");
            }

            String shooter = g.currentTurn;
            if (shooter.isEmpty() || g.sides.size() != 2) {
                throw new Exception("Both players must place ships before shooting");
            }

            String target = g.sides.get(0).equals(shooter) ? g.sides.get(1) : g.sides.get(0);
            int[][] targetBoard = g.boards.get(target);
            if (targetBoard == null) {
                throw new Exception("Both players must place ships before shooting");
            }

            if (targetBoard[row][col] < 0) {
                throw new Exception("Cell already shot");
            }

            String result = "miss";
            int value = targetBoard[row][col];
            if (value > 0) {
                targetBoard[row][col] = -value;
                List<Game.Cell> ship = g.ships.get(target).get(value - 1);
                boolean sunk = true;
                for (Game.Cell c : ship) {
                    if (targetBoard[c.r()][c.c()] >= 0) {
                        sunk = false;
                        break;
                    }
                }
                result = sunk ? "sink" : "hit";

                boolean noShipsLeft = true;
                for (List<Game.Cell> s : g.ships.get(target)) {
                    for (Game.Cell c : s) {
                        if (targetBoard[c.r()][c.c()] >= 0) {
                            noShipsLeft = false;
                            break;
                        }
                    }
                    if (!noShipsLeft) {
                        break;
                    }
                }
                if (noShipsLeft) {
                    g.gameOver = true;
                    g.winner = Optional.of(shooter);
                }
            } else {
                targetBoard[row][col] = -999;
            }

            g.shots.add(new Types.ShotRecord(shooter, row, col, result));
            g.currentTurn = target;

            return new Types.ShotResult(result, g.gameOver, g.winner);
        }
    }

    public static Types.GameInfo getGameInfo(String gameId) throws Exception {
        Game g = getGame(gameId);
        if (g == null) {
            throw new Exception("Game not found");
        }
        synchronized (g) {
            return new Types.GameInfo(g.id, g.currentTurn, List.copyOf(g.sides));
        }
    }

    private static boolean inBounds(int r, int c) {
        return r >= 0 && r < Types.BOARD_SIZE && c >= 0 && c < Types.BOARD_SIZE;
    }

    private static String randomGameId() {
        var rng = ThreadLocalRandom.current();
        char[] chars = "abcdefghijklmnopqrstuvwxyz0123456789".toCharArray();
        StringBuilder sb = new StringBuilder(9);
        for (int i = 0; i < 9; i++) {
            sb.append(chars[rng.nextInt(chars.length)]);
        }
        return "g_" + System.nanoTime() + "_" + sb;
    }
}

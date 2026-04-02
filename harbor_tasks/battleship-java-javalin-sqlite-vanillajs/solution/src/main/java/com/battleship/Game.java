package com.battleship;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/** In-memory game state keyed by game id. */
final class Game {
    String id;
    final Map<String, int[][]> boards = new HashMap<>();
    final Map<String, List<List<Cell>>> ships = new HashMap<>();
    final List<String> sides = new ArrayList<>();
    String currentTurn = "";
    final List<Types.ShotRecord> shots = new ArrayList<>();
    boolean gameOver;
    Optional<String> winner = Optional.empty();

    record Cell(int r, int c) {}

    Game(String id) {
        this.id = id;
    }
}

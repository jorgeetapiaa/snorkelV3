package com.battleship;

import java.util.List;
import java.util.Optional;

/** TODO: shared types for engine, API, CLI. */
public final class Types {
    public static final int BOARD_SIZE = 10;
    public static final List<Integer> FLEET = List.of(5, 4, 3, 3, 2);

    public record Placement(int row, int col, int length, String orientation) {}

    public record ShotResult(String result, boolean gameOver, Optional<String> winner) {}

    private Types() {}
}

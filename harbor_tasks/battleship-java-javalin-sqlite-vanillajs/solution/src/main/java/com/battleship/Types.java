package com.battleship;

import java.util.List;
import java.util.Optional;

public final class Types {

    public static final int BOARD_SIZE = 10;
    public static final List<Integer> FLEET = List.of(5, 4, 3, 3, 2);

    public record Placement(int row, int col, int length, String orientation) {}

    public record ShotResult(String result, boolean gameOver, Optional<String> winner) {}

    public record ShotRecord(String shooter, int row, int col, String result) {}

    public record GameInfo(String id, String currentTurn, List<String> sides) {}

    public record GameRecord(
            String id,
            String player1Id,
            String player2Id,
            String state,
            boolean found) {}

    public record HistoryEntry(String shooterId, int row, int col, String result) {}

    public record ScoreEntry(String playerId, String name, int wins, int totalGames) {}

    private Types() {}
}

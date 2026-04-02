package com.battleship;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import io.javalin.Javalin;
import io.javalin.http.Context;
import io.javalin.http.HttpStatus;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ThreadLocalRandom;

public final class ServerMain {

    /** Include null fields (e.g. shot winner) so clients always see gameOver/result/winner keys. */
    private static final Gson GSON = new GsonBuilder().serializeNulls().create();

    private ServerMain() {}

    public static void main(String[] args) throws Exception {
        Db.initDb();

        int port = 5000;
        String portEnv = System.getenv("PORT");
        if (portEnv != null && !portEnv.isEmpty()) {
            try {
                port = Integer.parseInt(portEnv);
            } catch (NumberFormatException ignored) {
            }
        }

        Javalin app =
                Javalin.create(
                        cfg -> {
                            cfg.http.defaultContentType = "application/json";
                            cfg.showJavalinBanner = false;
                        });

        app.before(
                ctx -> {
                    setCors(ctx);
                });

        app.options("/*", ctx -> {
            setCors(ctx);
            ctx.status(204);
        });

        app.get("/health", ctx -> jsonOk(ctx, 200, "{\"status\":\"ok\"}"));

        app.post("/register", ServerMain::handleRegister);
        app.post("/games", ServerMain::handleCreateGame);
        app.post("/games/{gameId}/join", ServerMain::handleJoin);
        app.post("/games/{gameId}/place", ServerMain::handlePlace);
        app.post("/games/{gameId}/shots", ServerMain::handleShots);
        app.get("/games/{gameId}/history", ServerMain::handleHistory);
        app.get("/games/{gameId}", ServerMain::handleGetGame);
        app.get("/scores", ServerMain::handleScores);

        app.error(HttpStatus.NOT_FOUND, ctx -> {
            if (ctx.result() == null || ctx.result().isEmpty()) {
                setCors(ctx);
                ctx.contentType("application/json");
                ctx.result("{\"error\":\"Not found\"}");
            }
        });

        app.start("0.0.0.0", port);
    }

    private static void setCors(Context ctx) {
        ctx.header("Access-Control-Allow-Origin", "*");
        ctx.header("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
        ctx.header("Access-Control-Allow-Headers", "Content-Type");
    }

    private static void jsonOk(Context ctx, int status, String jsonBody) {
        setCors(ctx);
        ctx.status(status);
        ctx.contentType("application/json");
        ctx.result(jsonBody);
    }

    private static void jsonErr(Context ctx, int status, String msg) {
        JsonObject o = new JsonObject();
        o.addProperty("error", msg);
        jsonOk(ctx, status, GSON.toJson(o));
    }

    private static String randStr(int n) {
        char[] chars = "abcdefghijklmnopqrstuvwxyz0123456789".toCharArray();
        var rng = ThreadLocalRandom.current();
        StringBuilder sb = new StringBuilder(n);
        for (int i = 0; i < n; i++) {
            sb.append(chars[rng.nextInt(chars.length)]);
        }
        return sb.toString();
    }

    private static String makePlayerId() {
        long ms = System.currentTimeMillis();
        return "pl_" + ms + "_" + randStr(9);
    }

    private static String sideForPlayer(Types.GameRecord rec, String pid) {
        if (rec.player1Id().equals(pid)) {
            return "p1";
        }
        if (!rec.player2Id().isEmpty() && rec.player2Id().equals(pid)) {
            return "p2";
        }
        return "";
    }

    private static String sideToPlayer(Types.GameRecord rec, String side) {
        if ("p1".equals(side)) {
            return rec.player1Id();
        }
        if ("p2".equals(side)) {
            return rec.player2Id();
        }
        return "";
    }

    private static void handleRegister(Context ctx) throws Exception {
        String name = "Player";
        try {
            if (ctx.body() != null && !ctx.body().isEmpty()) {
                JsonObject body = JsonParser.parseString(ctx.body()).getAsJsonObject();
                if (body.has("name") && body.get("name").isJsonPrimitive()) {
                    String n = body.get("name").getAsString();
                    if (!n.isEmpty()) {
                        name = n;
                    }
                }
            }
        } catch (Exception ignored) {
        }
        String pid = makePlayerId();
        Db.insertPlayer(pid, name);
        JsonObject out = new JsonObject();
        out.addProperty("playerId", pid);
        out.addProperty("name", name);
        jsonOk(ctx, 201, GSON.toJson(out));
    }

    private static void handleCreateGame(Context ctx) throws Exception {
        JsonObject body;
        try {
            body = JsonParser.parseString(ctx.body()).getAsJsonObject();
        } catch (Exception e) {
            jsonErr(ctx, 400, "playerId required");
            return;
        }
        if (!body.has("playerId") || !body.get("playerId").isJsonPrimitive()) {
            jsonErr(ctx, 400, "playerId required");
            return;
        }
        String playerId = body.get("playerId").getAsString();
        if (playerId.isEmpty()) {
            jsonErr(ctx, 400, "playerId required");
            return;
        }
        Db.insertPlayer(playerId, playerId);
        String gameId = Engine.createGame();
        Db.createGameRecord(gameId, playerId);
        JsonObject out = new JsonObject();
        out.addProperty("gameId", gameId);
        out.addProperty("playerId", playerId);
        out.addProperty("status", "waiting");
        jsonOk(ctx, 201, GSON.toJson(out));
    }

    private static void handleJoin(Context ctx) throws Exception {
        String gameId = ctx.pathParam("gameId");
        JsonObject body;
        try {
            body = JsonParser.parseString(ctx.body()).getAsJsonObject();
        } catch (Exception e) {
            jsonErr(ctx, 400, "playerId required");
            return;
        }
        if (!body.has("playerId") || !body.get("playerId").isJsonPrimitive()) {
            jsonErr(ctx, 400, "playerId required");
            return;
        }
        String playerId = body.get("playerId").getAsString();
        if (playerId.isEmpty()) {
            jsonErr(ctx, 400, "playerId required");
            return;
        }
        Types.GameRecord rec = Db.getGameRecord(gameId);
        if (!rec.found()) {
            jsonErr(ctx, 404, "Game not found");
            return;
        }
        if (!rec.player2Id().isEmpty()) {
            jsonErr(ctx, 400, "Game full");
            return;
        }
        Db.insertPlayer(playerId, playerId);
        Db.joinGameRecord(gameId, playerId);
        JsonObject out = new JsonObject();
        out.addProperty("gameId", gameId);
        out.addProperty("status", "active");
        jsonOk(ctx, 200, GSON.toJson(out));
    }

    private static void handlePlace(Context ctx) throws Exception {
        String gameId = ctx.pathParam("gameId");
        JsonObject body;
        try {
            body = JsonParser.parseString(ctx.body()).getAsJsonObject();
        } catch (Exception e) {
            jsonErr(ctx, 400, "playerId and ships required");
            return;
        }
        if (!body.has("playerId") || !body.has("ships")) {
            jsonErr(ctx, 400, "playerId and ships required");
            return;
        }
        String playerId = body.get("playerId").getAsString();
        Types.GameRecord rec = Db.getGameRecord(gameId);
        if (!rec.found()) {
            jsonErr(ctx, 404, "Game or player not found");
            return;
        }
        String side = sideForPlayer(rec, playerId);
        if (side.isEmpty()) {
            jsonErr(ctx, 404, "Game or player not found");
            return;
        }
        JsonArray arr = body.getAsJsonArray("ships");
        List<Types.Placement> placements = new ArrayList<>();
        for (JsonElement el : arr) {
            JsonObject s = el.getAsJsonObject();
            int row = s.has("row") ? s.get("row").getAsInt() : 0;
            int col = s.has("col") ? s.get("col").getAsInt() : 0;
            int length = s.has("length") ? s.get("length").getAsInt() : 0;
            String orient = s.has("orientation") ? s.get("orientation").getAsString() : "horizontal";
            placements.add(new Types.Placement(row, col, length, orient));
        }
        String err = Engine.placeShips(gameId, side, placements);
        if (!err.isEmpty()) {
            jsonErr(ctx, 400, err);
            return;
        }
        jsonOk(ctx, 200, "{\"ok\":true}");
    }

    private static void handleShots(Context ctx) throws Exception {
        String gameId = ctx.pathParam("gameId");
        JsonObject body;
        try {
            body = JsonParser.parseString(ctx.body()).getAsJsonObject();
        } catch (Exception e) {
            jsonErr(ctx, 400, "playerId, row, col required");
            return;
        }
        if (!body.has("playerId") || !body.has("row") || !body.has("col")) {
            jsonErr(ctx, 400, "playerId, row, col required");
            return;
        }
        String playerId = body.get("playerId").getAsString();
        int row = body.get("row").getAsInt();
        int col = body.get("col").getAsInt();
        Types.GameRecord rec = Db.getGameRecord(gameId);
        if (!rec.found()) {
            jsonErr(ctx, 404, "Game or player not found");
            return;
        }
        String playerSide = sideForPlayer(rec, playerId);
        if (playerSide.isEmpty()) {
            jsonErr(ctx, 404, "Game or player not found");
            return;
        }
        try {
            Types.GameInfo info = Engine.getGameInfo(gameId);
            if (!info.currentTurn().equals(playerSide)) {
                jsonErr(ctx, 400, "Not your turn");
                return;
            }
        } catch (Exception e) {
            jsonErr(ctx, 404, "Game not found");
            return;
        }
        try {
            Types.ShotResult sr = Engine.fireShot(gameId, row, col);
            Db.recordShot(gameId, playerId, row, col, sr.result());

            JsonElement winnerVal = JsonNull.INSTANCE;
            if (sr.gameOver() && sr.winner().isPresent()) {
                String winnerSide = sr.winner().get();
                String winnerPlayerId = sideToPlayer(rec, winnerSide);
                winnerVal = new com.google.gson.JsonPrimitive(winnerPlayerId);
                String loserSide = "p2".equals(winnerSide) ? "p1" : "p2";
                String loserPlayerId = sideToPlayer(rec, loserSide);
                if (!winnerPlayerId.isEmpty() && !loserPlayerId.isEmpty()) {
                    Db.updateScores(winnerPlayerId, loserPlayerId);
                }
                Db.markFinished(gameId);
            }
            JsonObject out = new JsonObject();
            out.addProperty("result", sr.result());
            out.addProperty("gameOver", sr.gameOver());
            out.add("winner", winnerVal);
            jsonOk(ctx, 200, GSON.toJson(out));
        } catch (Exception e) {
            jsonErr(ctx, 400, e.getMessage());
        }
    }

    private static void handleHistory(Context ctx) throws Exception {
        String gameId = ctx.pathParam("gameId");
        Types.GameRecord rec = Db.getGameRecord(gameId);
        if (!rec.found()) {
            jsonErr(ctx, 404, "Game not found");
            return;
        }
        List<Types.HistoryEntry> history = Db.getHistory(gameId);
        JsonArray histArr = new JsonArray();
        for (Types.HistoryEntry h : history) {
            JsonObject row = new JsonObject();
            row.addProperty("shooterId", h.shooterId());
            row.addProperty("row", h.row());
            row.addProperty("col", h.col());
            row.addProperty("result", h.result());
            histArr.add(row);
        }
        JsonObject out = new JsonObject();
        out.addProperty("gameId", gameId);
        out.add("history", histArr);
        jsonOk(ctx, 200, GSON.toJson(out));
    }

    private static void handleGetGame(Context ctx) throws Exception {
        String gameId = ctx.pathParam("gameId");
        Types.GameRecord rec = Db.getGameRecord(gameId);
        if (!rec.found()) {
            jsonErr(ctx, 404, "Game not found");
            return;
        }
        String currentTurnPlayer = "";
        try {
            Types.GameInfo info = Engine.getGameInfo(gameId);
            currentTurnPlayer = sideToPlayer(rec, info.currentTurn());
        } catch (Exception ignored) {
        }
        JsonObject out = new JsonObject();
        out.addProperty("gameId", rec.id());
        out.addProperty("status", rec.state());
        out.addProperty("player1Id", rec.player1Id());
        out.add("player2Id", rec.player2Id().isEmpty() ? JsonNull.INSTANCE : new com.google.gson.JsonPrimitive(rec.player2Id()));
        out.addProperty("currentTurn", currentTurnPlayer);
        jsonOk(ctx, 200, GSON.toJson(out));
    }

    private static void handleScores(Context ctx) throws Exception {
        List<Types.ScoreEntry> scores = Db.getScores();
        JsonArray arr = new JsonArray();
        for (Types.ScoreEntry s : scores) {
            JsonObject row = new JsonObject();
            row.addProperty("playerId", s.playerId());
            row.addProperty("name", s.name());
            row.addProperty("wins", s.wins());
            row.addProperty("totalGames", s.totalGames());
            arr.add(row);
        }
        JsonObject out = new JsonObject();
        out.add("scores", arr);
        jsonOk(ctx, 200, GSON.toJson(out));
    }
}

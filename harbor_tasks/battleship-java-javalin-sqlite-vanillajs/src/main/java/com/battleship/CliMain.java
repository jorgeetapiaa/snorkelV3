package com.battleship;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public final class CliMain {

    private static String apiBase = "http://127.0.0.1:5000";
    private static final Gson GSON = new Gson();
    private static final HttpClient HTTP =
            HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();

    private CliMain() {}

    public static void main(String[] args) throws Exception {
        String envUrl = System.getenv("API_BASE_URL");
        if (envUrl != null && !envUrl.isEmpty()) {
            apiBase = envUrl;
        }
        if (args.length < 1) {
            System.err.println(
                    "Usage: game-cli <register|create-game|join-game|place|fire|status|run-demo> [options]");
            System.exit(1);
        }
        String cmd = args[0];
        Map<String, String> parsed = parseArgs(args, 1);
        switch (cmd) {
            case "register" -> cmdRegister(parsed);
            case "create-game" -> cmdCreateGame(parsed);
            case "join-game" -> cmdJoinGame(parsed);
            case "place" -> cmdPlace(parsed);
            case "fire" -> cmdFire(parsed);
            case "status" -> cmdStatus(parsed);
            case "run-demo" -> cmdRunDemo(parsed);
            default -> {
                System.err.println("Unknown command: " + cmd);
                System.exit(1);
            }
        }
    }

    private static Map<String, String> parseArgs(String[] args, int start) {
        Map<String, String> m = new HashMap<>();
        for (int i = start; i < args.length; i++) {
            String arg = args[i];
            if (arg.startsWith("--") && arg.length() > 2 && i + 1 < args.length) {
                m.put(arg.substring(2), args[++i]);
            }
        }
        return m;
    }

    private static record ApiResult(int status, JsonObject data) {}

    private static ApiResult callApi(String path, String method, JsonObject body) throws Exception {
        String url = apiBase + path;
        HttpRequest.Builder b = HttpRequest.newBuilder().uri(URI.create(url)).timeout(Duration.ofSeconds(30));
        if ("POST".equals(method)) {
            b.header("Content-Type", "application/json");
            b.POST(HttpRequest.BodyPublishers.ofString(GSON.toJson(body)));
        } else {
            b.GET();
        }
        HttpResponse<String> resp = HTTP.send(b.build(), HttpResponse.BodyHandlers.ofString());
        int code = resp.statusCode();
        JsonObject data = new JsonObject();
        if (resp.body() != null && !resp.body().isEmpty()) {
            try {
                data = JsonParser.parseString(resp.body()).getAsJsonObject();
            } catch (Exception e) {
                data.addProperty("raw", resp.body());
            }
        }
        if (code >= 400) {
            System.err.println(resp.body());
            System.exit(1);
        }
        return new ApiResult(code, data);
    }

    private static void ensureOutputDir() throws Exception {
        Files.createDirectories(Path.of("/app/output"));
    }

    private static void writeJsonFile(String path, JsonObject data) throws Exception {
        Files.writeString(Path.of(path), GSON.toJson(data));
    }

    private static JsonObject readJsonFile(String path) throws Exception {
        Path p = Path.of(path);
        if (!Files.isRegularFile(p)) {
            return new JsonObject();
        }
        try {
            return JsonParser.parseString(Files.readString(p)).getAsJsonObject();
        } catch (Exception e) {
            return new JsonObject();
        }
    }

    private static void cmdRegister(Map<String, String> args) throws Exception {
        String name =
                args.containsKey("name") ? args.get("name") : "Player";
        ApiResult res = callApi("/register", "POST", jsonOf("name", name));
        ensureOutputDir();
        String pid = res.data.get("playerId").getAsString();
        JsonObject session = new JsonObject();
        session.addProperty("playerId", pid);
        writeJsonFile("/app/output/session.json", session);
        System.out.println(GSON.toJson(session));
    }

    private static JsonObject jsonOf(String k, String v) {
        JsonObject o = new JsonObject();
        o.addProperty(k, v);
        return o;
    }

    private static void cmdCreateGame(Map<String, String> args) throws Exception {
        if (!args.containsKey("playerId")) {
            System.err.println("Missing --playerId");
            System.exit(1);
        }
        String playerId = args.get("playerId");
        ApiResult res = callApi("/games", "POST", jsonOf("playerId", playerId));
        ensureOutputDir();
        JsonObject session = readJsonFile("/app/output/session.json");
        if (res.data.has("gameId")) {
            session.add("gameId", res.data.get("gameId"));
        }
        session.addProperty("playerId", playerId);
        writeJsonFile("/app/output/session.json", session);
        System.out.println(GSON.toJson(res.data));
    }

    private static void cmdJoinGame(Map<String, String> args) throws Exception {
        if (!args.containsKey("gameId") || !args.containsKey("playerId")) {
            System.err.println("Missing --gameId or --playerId");
            System.exit(1);
        }
        String gameId = args.get("gameId");
        String playerId = args.get("playerId");
        JsonObject body = new JsonObject();
        body.addProperty("playerId", playerId);
        ApiResult res = callApi("/games/" + gameId + "/join", "POST", body);
        System.out.println(GSON.toJson(res.data));
    }

    private static void cmdPlace(Map<String, String> args) throws Exception {
        if (!args.containsKey("gameId") || !args.containsKey("playerId") || !args.containsKey("ships")) {
            System.err.println("Missing --gameId, --playerId, or --ships");
            System.exit(1);
        }
        String gameId = args.get("gameId");
        String playerId = args.get("playerId");
        JsonArray ships = JsonParser.parseString(args.get("ships")).getAsJsonArray();
        JsonObject body = new JsonObject();
        body.addProperty("playerId", playerId);
        body.add("ships", ships);
        ApiResult res = callApi("/games/" + gameId + "/place", "POST", body);
        System.out.println(GSON.toJson(res.data));
    }

    private static void cmdFire(Map<String, String> args) throws Exception {
        if (!args.containsKey("gameId")
                || !args.containsKey("playerId")
                || !args.containsKey("row")
                || !args.containsKey("col")) {
            System.err.println("Missing --gameId, --playerId, --row, or --col");
            System.exit(1);
        }
        String gameId = args.get("gameId");
        String playerId = args.get("playerId");
        int row = Integer.parseInt(args.get("row"));
        int col = Integer.parseInt(args.get("col"));
        JsonObject body = new JsonObject();
        body.addProperty("playerId", playerId);
        body.addProperty("row", row);
        body.addProperty("col", col);
        ApiResult res = callApi("/games/" + gameId + "/shots", "POST", body);
        System.out.println(GSON.toJson(res.data));
    }

    private static void cmdStatus(Map<String, String> args) throws Exception {
        if (!args.containsKey("gameId")) {
            System.err.println("Missing --gameId");
            System.exit(1);
        }
        String gameId = args.get("gameId");
        String url = apiBase + "/games/" + gameId;
        HttpRequest req =
                HttpRequest.newBuilder().uri(URI.create(url)).GET().timeout(Duration.ofSeconds(30)).build();
        HttpResponse<String> resp = HTTP.send(req, HttpResponse.BodyHandlers.ofString());
        if (resp.statusCode() >= 400) {
            System.err.println(resp.body());
            System.exit(1);
        }
        System.out.println(resp.body());
    }

    private static final JsonArray FLEET_P1 =
            GSON.toJsonTree(
                            List.of(
                                    Map.of("row", 0, "col", 0, "length", 5, "orientation", "horizontal"),
                                    Map.of("row", 2, "col", 0, "length", 4, "orientation", "horizontal"),
                                    Map.of("row", 4, "col", 0, "length", 3, "orientation", "horizontal"),
                                    Map.of("row", 6, "col", 0, "length", 3, "orientation", "horizontal"),
                                    Map.of("row", 8, "col", 0, "length", 2, "orientation", "horizontal")))
                    .getAsJsonArray();

    private static final JsonArray FLEET_P2 =
            GSON.toJsonTree(
                            List.of(
                                    Map.of("row", 0, "col", 6, "length", 5, "orientation", "vertical"),
                                    Map.of("row", 1, "col", 8, "length", 4, "orientation", "vertical"),
                                    Map.of("row", 6, "col", 6, "length", 3, "orientation", "vertical"),
                                    Map.of("row", 6, "col", 8, "length", 3, "orientation", "vertical"),
                                    Map.of("row", 8, "col", 1, "length", 2, "orientation", "horizontal")))
                    .getAsJsonArray();

    private static final int[][] P2_SHIP_CELLS = {
        {0, 6}, {1, 6}, {2, 6}, {3, 6}, {4, 6},
        {1, 8}, {2, 8}, {3, 8}, {4, 8},
        {6, 6}, {7, 6}, {8, 6},
        {6, 8}, {7, 8}, {8, 8},
        {8, 1}, {8, 2},
    };

    private static final int[][] P2_MISS_CELLS = {
        {9, 9}, {9, 8}, {9, 7}, {9, 6}, {9, 5}, {9, 4}, {9, 3}, {9, 2}, {9, 1},
        {7, 9}, {6, 9}, {5, 9}, {4, 9}, {3, 9}, {2, 9}, {1, 9}, {0, 9},
    };

    private static void cmdRunDemo(Map<String, String> args) throws Exception {
        String name = args.getOrDefault("name", "DemoRunner");
        ApiResult p1r = callApi("/register", "POST", jsonOf("name", name + "_1"));
        ApiResult p2r = callApi("/register", "POST", jsonOf("name", name + "_2"));
        String pid1 = p1r.data.get("playerId").getAsString();
        String pid2 = p2r.data.get("playerId").getAsString();

        ApiResult g1 = callApi("/games", "POST", jsonOf("playerId", pid1));
        String gid = g1.data.get("gameId").getAsString();
        JsonObject joinBody = new JsonObject();
        joinBody.addProperty("playerId", pid2);
        callApi("/games/" + gid + "/join", "POST", joinBody);

        JsonObject place1 = new JsonObject();
        place1.addProperty("playerId", pid1);
        place1.add("ships", FLEET_P1);
        callApi("/games/" + gid + "/place", "POST", place1);
        JsonObject place2 = new JsonObject();
        place2.addProperty("playerId", pid2);
        place2.add("ships", FLEET_P2);
        callApi("/games/" + gid + "/place", "POST", place2);

        com.google.gson.JsonElement winner = com.google.gson.JsonNull.INSTANCE;
        for (int idx = 0; idx < P2_SHIP_CELLS.length; idx++) {
            int row = P2_SHIP_CELLS[idx][0];
            int col = P2_SHIP_CELLS[idx][1];
            JsonObject shotBody = new JsonObject();
            shotBody.addProperty("playerId", pid1);
            shotBody.addProperty("row", row);
            shotBody.addProperty("col", col);
            ApiResult shot = callApi("/games/" + gid + "/shots", "POST", shotBody);
            winner = shot.data.get("winner");
            if (shot.data.has("gameOver") && shot.data.get("gameOver").getAsBoolean()) {
                break;
            }

            int mr = P2_MISS_CELLS[idx % P2_MISS_CELLS.length][0];
            int mc = P2_MISS_CELLS[idx % P2_MISS_CELLS.length][1];
            JsonObject p2shotBody = new JsonObject();
            p2shotBody.addProperty("playerId", pid2);
            p2shotBody.addProperty("row", mr);
            p2shotBody.addProperty("col", mc);
            ApiResult p2shot = callApi("/games/" + gid + "/shots", "POST", p2shotBody);
            winner = p2shot.data.get("winner");
            if (p2shot.data.has("gameOver") && p2shot.data.get("gameOver").getAsBoolean()) {
                break;
            }
        }

        String url = apiBase + "/games/" + gid + "/history";
        HttpRequest req =
                HttpRequest.newBuilder().uri(URI.create(url)).GET().timeout(Duration.ofSeconds(30)).build();
        HttpResponse<String> hresp = HTTP.send(req, HttpResponse.BodyHandlers.ofString());
        if (hresp.statusCode() >= 400) {
            System.err.println(hresp.body());
            System.exit(1);
        }
        JsonObject hist = JsonParser.parseString(hresp.body()).getAsJsonObject();
        JsonArray shots = hist.has("history") ? hist.getAsJsonArray("history") : new JsonArray();

        JsonObject summary = new JsonObject();
        summary.addProperty("gameId", gid);
        summary.add("winner", winner);
        summary.add("shots", shots);
        ensureOutputDir();
        writeJsonFile("/app/output/game_summary.json", summary);
        System.out.println(GSON.toJson(summary));
    }
}

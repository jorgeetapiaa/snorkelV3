#include <nlohmann/json.hpp>
#include <curl/curl.h>

#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <sys/stat.h>
#include <vector>

using json = nlohmann::json;

static std::string g_api_base = "http://127.0.0.1:5000";

static size_t write_cb(void* ptr, size_t size, size_t nmemb, void* userdata) {
    auto* s = static_cast<std::string*>(userdata);
    s->append(static_cast<char*>(ptr), size * nmemb);
    return size * nmemb;
}

struct ApiResult {
    long status;
    json data;
};

static ApiResult call_api(const std::string& path, const std::string& method,
                          const json& body = json()) {
    CURL* curl = curl_easy_init();
    std::string response_body;
    std::string url = g_api_base + path;

    curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_cb);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &response_body);

    struct curl_slist* headers = nullptr;
    std::string post_data;

    if (method == "POST") {
        post_data = body.dump();
        headers = curl_slist_append(headers, "Content-Type: application/json");
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, post_data.c_str());
    }

    curl_easy_perform(curl);
    long http_code = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &http_code);
    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);

    json data;
    if (!response_body.empty()) {
        try { data = json::parse(response_body); } catch (...) {
            data = {{"raw", response_body}};
        }
    }
    if (http_code >= 400) {
        std::cerr << response_body << std::endl;
        exit(1);
    }
    return {http_code, data};
}

static void ensure_output_dir() {
    mkdir("/app/output", 0755);
}

static std::map<std::string, std::string> parse_args(int argc, char* argv[], int start) {
    std::map<std::string, std::string> m;
    for (int i = start; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg.size() > 2 && arg.substr(0, 2) == "--") {
            std::string key = arg.substr(2);
            if (i + 1 < argc) {
                m[key] = argv[++i];
            }
        }
    }
    return m;
}

static void write_json_file(const std::string& path, const json& data) {
    std::ofstream f(path);
    f << data.dump(2) << std::endl;
}

static json read_json_file(const std::string& path) {
    std::ifstream f(path);
    if (!f.is_open()) return json::object();
    json data;
    try { f >> data; } catch (...) { data = json::object(); }
    return data;
}

static void cmd_register(const std::map<std::string, std::string>& args) {
    std::string name = "Player";
    auto it = args.find("name");
    if (it != args.end()) name = it->second;
    auto [status, data] = call_api("/register", "POST", {{"name", name}});
    ensure_output_dir();
    auto pid = data["playerId"].get<std::string>();
    json session = {{"playerId", pid}};
    write_json_file("/app/output/session.json", session);
    std::cout << session.dump(2) << std::endl;
}

static void cmd_create_game(const std::map<std::string, std::string>& args) {
    auto it = args.find("playerId");
    if (it == args.end()) { std::cerr << "Missing --playerId\n"; exit(1); }
    auto player_id = it->second;
    auto [status, data] = call_api("/games", "POST", {{"playerId", player_id}});
    ensure_output_dir();
    auto session = read_json_file("/app/output/session.json");
    if (data.contains("gameId")) session["gameId"] = data["gameId"];
    session["playerId"] = player_id;
    write_json_file("/app/output/session.json", session);
    std::cout << data.dump(2) << std::endl;
}

static void cmd_join_game(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    auto pit = args.find("playerId");
    if (git == args.end() || pit == args.end()) {
        std::cerr << "Missing --gameId or --playerId\n"; exit(1);
    }
    auto [status, data] = call_api("/games/" + git->second + "/join", "POST",
                                    {{"playerId", pit->second}});
    std::cout << data.dump(2) << std::endl;
}

static void cmd_place(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    auto pit = args.find("playerId");
    auto sit = args.find("ships");
    if (git == args.end() || pit == args.end() || sit == args.end()) {
        std::cerr << "Missing --gameId, --playerId, or --ships\n"; exit(1);
    }
    json ships = json::parse(sit->second);
    auto [status, data] = call_api("/games/" + git->second + "/place", "POST",
                                    {{"playerId", pit->second}, {"ships", ships}});
    std::cout << data.dump(2) << std::endl;
}

static void cmd_fire(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    auto pit = args.find("playerId");
    auto rit = args.find("row");
    auto cit = args.find("col");
    if (git == args.end() || pit == args.end() || rit == args.end() || cit == args.end()) {
        std::cerr << "Missing --gameId, --playerId, --row, or --col\n"; exit(1);
    }
    int row = std::stoi(rit->second);
    int col = std::stoi(cit->second);
    auto [status, data] = call_api("/games/" + git->second + "/shots", "POST",
                                    {{"playerId", pit->second}, {"row", row}, {"col", col}});
    std::cout << data.dump(2) << std::endl;
}

static void cmd_status(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    if (git == args.end()) { std::cerr << "Missing --gameId\n"; exit(1); }
    auto [status, data] = call_api("/games/" + git->second, "GET");
    std::cout << data.dump(2) << std::endl;
}

static const std::vector<json> fleet_p1 = {
    {{"row", 0}, {"col", 0}, {"length", 5}, {"orientation", "horizontal"}},
    {{"row", 2}, {"col", 0}, {"length", 4}, {"orientation", "horizontal"}},
    {{"row", 4}, {"col", 0}, {"length", 3}, {"orientation", "horizontal"}},
    {{"row", 6}, {"col", 0}, {"length", 3}, {"orientation", "horizontal"}},
    {{"row", 8}, {"col", 0}, {"length", 2}, {"orientation", "horizontal"}},
};
static const std::vector<json> fleet_p2 = {
    {{"row", 0}, {"col", 6}, {"length", 5}, {"orientation", "vertical"}},
    {{"row", 1}, {"col", 8}, {"length", 4}, {"orientation", "vertical"}},
    {{"row", 6}, {"col", 6}, {"length", 3}, {"orientation", "vertical"}},
    {{"row", 6}, {"col", 8}, {"length", 3}, {"orientation", "vertical"}},
    {{"row", 8}, {"col", 1}, {"length", 2}, {"orientation", "horizontal"}},
};
static const int p2_ship_cells[][2] = {
    {0,6},{1,6},{2,6},{3,6},{4,6},
    {1,8},{2,8},{3,8},{4,8},
    {6,6},{7,6},{8,6},
    {6,8},{7,8},{8,8},
    {8,1},{8,2},
};
static const int p2_miss_cells[][2] = {
    {9,9},{9,8},{9,7},{9,6},{9,5},{9,4},{9,3},{9,2},{9,1},
    {7,9},{6,9},{5,9},{4,9},{3,9},{2,9},{1,9},{0,9},
};
static constexpr int N_SHIP_CELLS = 17;
static constexpr int N_MISS_CELLS = 17;

static void cmd_run_demo(const std::map<std::string, std::string>& args) {
    std::string name = "DemoRunner";
    auto it = args.find("name");
    if (it != args.end()) name = it->second;

    auto [s1, p1] = call_api("/register", "POST", {{"name", name + "_1"}});
    auto [s2, p2] = call_api("/register", "POST", {{"name", name + "_2"}});
    auto pid1 = p1["playerId"].get<std::string>();
    auto pid2 = p2["playerId"].get<std::string>();

    auto [s3, g1] = call_api("/games", "POST", {{"playerId", pid1}});
    auto gid = g1["gameId"].get<std::string>();
    call_api("/games/" + gid + "/join", "POST", {{"playerId", pid2}});
    call_api("/games/" + gid + "/place", "POST", {{"playerId", pid1}, {"ships", fleet_p1}});
    call_api("/games/" + gid + "/place", "POST", {{"playerId", pid2}, {"ships", fleet_p2}});

    json winner = nullptr;
    for (int idx = 0; idx < N_SHIP_CELLS; ++idx) {
        int row = p2_ship_cells[idx][0], col = p2_ship_cells[idx][1];
        auto [ss, shot] = call_api("/games/" + gid + "/shots", "POST",
                                    {{"playerId", pid1}, {"row", row}, {"col", col}});
        winner = shot["winner"];
        if (shot.value("gameOver", false)) break;

        int mr = p2_miss_cells[idx % N_MISS_CELLS][0];
        int mc = p2_miss_cells[idx % N_MISS_CELLS][1];
        auto [ss2, p2shot] = call_api("/games/" + gid + "/shots", "POST",
                                       {{"playerId", pid2}, {"row", mr}, {"col", mc}});
        winner = p2shot["winner"];
        if (p2shot.value("gameOver", false)) break;
    }

    auto [hs, hist] = call_api("/games/" + gid + "/history", "GET");
    json shots = json::array();
    if (hist.contains("history")) shots = hist["history"];

    json summary = {{"gameId", gid}, {"winner", winner}, {"shots", shots}};
    ensure_output_dir();
    write_json_file("/app/output/game_summary.json", summary);
    std::cout << summary.dump(2) << std::endl;
}

int main(int argc, char* argv[]) {
    curl_global_init(CURL_GLOBAL_DEFAULT);

    const char* env_url = std::getenv("API_BASE_URL");
    if (env_url && std::string(env_url).size() > 0) g_api_base = env_url;

    if (argc < 2) {
        std::cerr << "Usage: game-cli <register|create-game|join-game|place|fire|status|run-demo> [options]\n";
        return 1;
    }

    std::string cmd = argv[1];
    auto args = parse_args(argc, argv, 2);

    if (cmd == "register") cmd_register(args);
    else if (cmd == "create-game") cmd_create_game(args);
    else if (cmd == "join-game") cmd_join_game(args);
    else if (cmd == "place") cmd_place(args);
    else if (cmd == "fire") cmd_fire(args);
    else if (cmd == "status") cmd_status(args);
    else if (cmd == "run-demo") cmd_run_demo(args);
    else {
        std::cerr << "Unknown command: " << cmd << "\n";
        return 1;
    }

    curl_global_cleanup();
    return 0;
}

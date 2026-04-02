#include <crow/json.h>
#include <curl/curl.h>

#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <sys/stat.h>
#include <vector>

static std::string g_api_base = "http://127.0.0.1:5000";

static size_t write_cb(void* ptr, size_t size, size_t nmemb, void* userdata) {
    auto* s = static_cast<std::string*>(userdata);
    s->append(static_cast<char*>(ptr), size * nmemb);
    return size * nmemb;
}

struct ApiResult {
    long status;
    std::string body;
};

static ApiResult call_api(const std::string& path, const std::string& method,
                          const std::string& json_body = "") {
    CURL* curl = curl_easy_init();
    std::string response_body;
    std::string url = g_api_base + path;

    curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_cb);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &response_body);

    struct curl_slist* headers = nullptr;
    if (method == "POST") {
        headers = curl_slist_append(headers, "Content-Type: application/json");
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, json_body.c_str());
    }

    curl_easy_perform(curl);
    long http_code = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &http_code);
    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);

    if (http_code >= 400) {
        std::cerr << response_body << std::endl;
        exit(1);
    }
    return {http_code, response_body};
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

static void write_file(const std::string& path, const std::string& content) {
    std::ofstream f(path);
    f << content << std::endl;
}

static std::string read_file(const std::string& path) {
    std::ifstream f(path);
    if (!f.is_open()) return "{}";
    std::ostringstream ss;
    ss << f.rdbuf();
    return ss.str();
}

static std::string build_json_obj(const std::vector<std::pair<std::string, std::string>>& pairs) {
    crow::json::wvalue w;
    for (auto& [k, v] : pairs) w[k] = v;
    return w.dump();
}

static void cmd_register(const std::map<std::string, std::string>& args) {
    std::string name = "Player";
    auto it = args.find("name");
    if (it != args.end()) name = it->second;

    crow::json::wvalue req_body;
    req_body["name"] = name;
    auto [status, body] = call_api("/register", "POST", req_body.dump());

    auto data = crow::json::load(body);
    std::string pid = data["playerId"].s();

    ensure_output_dir();
    crow::json::wvalue session;
    session["playerId"] = pid;
    write_file("/app/output/session.json", session.dump());
    std::cout << session.dump() << std::endl;
}

static void cmd_create_game(const std::map<std::string, std::string>& args) {
    auto it = args.find("playerId");
    if (it == args.end()) { std::cerr << "Missing --playerId\n"; exit(1); }
    auto player_id = it->second;

    crow::json::wvalue req_body;
    req_body["playerId"] = player_id;
    auto [status, body] = call_api("/games", "POST", req_body.dump());

    auto data = crow::json::load(body);
    ensure_output_dir();

    std::string existing = read_file("/app/output/session.json");
    crow::json::wvalue session;
    auto prev = crow::json::load(existing);
    if (prev) {
        if (prev.has("playerId")) session["playerId"] = std::string(prev["playerId"].s());
    }
    session["playerId"] = player_id;
    if (data.has("gameId")) session["gameId"] = std::string(data["gameId"].s());
    write_file("/app/output/session.json", session.dump());
    std::cout << body << std::endl;
}

static void cmd_join_game(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    auto pit = args.find("playerId");
    if (git == args.end() || pit == args.end()) {
        std::cerr << "Missing --gameId or --playerId\n"; exit(1);
    }
    crow::json::wvalue req_body;
    req_body["playerId"] = pit->second;
    auto [status, body] = call_api("/games/" + git->second + "/join", "POST", req_body.dump());
    std::cout << body << std::endl;
}

static void cmd_place(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    auto pit = args.find("playerId");
    auto sit = args.find("ships");
    if (git == args.end() || pit == args.end() || sit == args.end()) {
        std::cerr << "Missing --gameId, --playerId, or --ships\n"; exit(1);
    }
    std::string payload = "{\"playerId\":\"" + pit->second + "\",\"ships\":" + sit->second + "}";
    auto [status, body] = call_api("/games/" + git->second + "/place", "POST", payload);
    std::cout << body << std::endl;
}

static void cmd_fire(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    auto pit = args.find("playerId");
    auto rit = args.find("row");
    auto cit = args.find("col");
    if (git == args.end() || pit == args.end() || rit == args.end() || cit == args.end()) {
        std::cerr << "Missing --gameId, --playerId, --row, or --col\n"; exit(1);
    }
    std::string payload = "{\"playerId\":\"" + pit->second
        + "\",\"row\":" + rit->second + ",\"col\":" + cit->second + "}";
    auto [status, body] = call_api("/games/" + git->second + "/shots", "POST", payload);
    std::cout << body << std::endl;
}

static void cmd_status(const std::map<std::string, std::string>& args) {
    auto git = args.find("gameId");
    if (git == args.end()) { std::cerr << "Missing --gameId\n"; exit(1); }
    auto [status, body] = call_api("/games/" + git->second, "GET");
    std::cout << body << std::endl;
}

struct ShipDef { int row; int col; int length; std::string orientation; };

static std::string ships_json(const std::vector<ShipDef>& ships) {
    std::ostringstream ss;
    ss << "[";
    for (size_t i = 0; i < ships.size(); ++i) {
        if (i > 0) ss << ",";
        ss << "{\"row\":" << ships[i].row << ",\"col\":" << ships[i].col
           << ",\"length\":" << ships[i].length
           << ",\"orientation\":\"" << ships[i].orientation << "\"}";
    }
    ss << "]";
    return ss.str();
}

static const std::vector<ShipDef> fleet_p1 = {
    {0,0,5,"horizontal"},{2,0,4,"horizontal"},{4,0,3,"horizontal"},
    {6,0,3,"horizontal"},{8,0,2,"horizontal"},
};
static const std::vector<ShipDef> fleet_p2 = {
    {0,6,5,"vertical"},{1,8,4,"vertical"},{6,6,3,"vertical"},
    {6,8,3,"vertical"},{8,1,2,"horizontal"},
};
static const int p2_ship_cells[][2] = {
    {0,6},{1,6},{2,6},{3,6},{4,6},{1,8},{2,8},{3,8},{4,8},
    {6,6},{7,6},{8,6},{6,8},{7,8},{8,8},{8,1},{8,2},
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

    crow::json::wvalue reg1;
    reg1["name"] = name + "_1";
    auto [s1, b1] = call_api("/register", "POST", reg1.dump());
    auto d1 = crow::json::load(b1);
    std::string pid1 = d1["playerId"].s();

    crow::json::wvalue reg2;
    reg2["name"] = name + "_2";
    auto [s2, b2] = call_api("/register", "POST", reg2.dump());
    auto d2 = crow::json::load(b2);
    std::string pid2 = d2["playerId"].s();

    crow::json::wvalue create_body;
    create_body["playerId"] = pid1;
    auto [s3, b3] = call_api("/games", "POST", create_body.dump());
    auto d3 = crow::json::load(b3);
    std::string gid = d3["gameId"].s();

    crow::json::wvalue join_body;
    join_body["playerId"] = pid2;
    call_api("/games/" + gid + "/join", "POST", join_body.dump());

    std::string place1 = "{\"playerId\":\"" + pid1 + "\",\"ships\":" + ships_json(fleet_p1) + "}";
    call_api("/games/" + gid + "/place", "POST", place1);
    std::string place2 = "{\"playerId\":\"" + pid2 + "\",\"ships\":" + ships_json(fleet_p2) + "}";
    call_api("/games/" + gid + "/place", "POST", place2);

    std::string winner_str = "null";
    for (int idx = 0; idx < N_SHIP_CELLS; ++idx) {
        int row = p2_ship_cells[idx][0], col = p2_ship_cells[idx][1];
        std::string payload = "{\"playerId\":\"" + pid1 + "\",\"row\":" + std::to_string(row)
            + ",\"col\":" + std::to_string(col) + "}";
        auto [ss1, sb1] = call_api("/games/" + gid + "/shots", "POST", payload);
        auto sd1 = crow::json::load(sb1);
        if (sd1.has("winner") && sd1["winner"].t() == crow::json::type::String) {
            winner_str = "\"" + std::string(sd1["winner"].s()) + "\"";
        }
        if (sd1.has("gameOver") && sd1["gameOver"].b()) break;

        int mr = p2_miss_cells[idx % N_MISS_CELLS][0];
        int mc = p2_miss_cells[idx % N_MISS_CELLS][1];
        std::string p2payload = "{\"playerId\":\"" + pid2 + "\",\"row\":" + std::to_string(mr)
            + ",\"col\":" + std::to_string(mc) + "}";
        auto [ss2, sb2] = call_api("/games/" + gid + "/shots", "POST", p2payload);
        auto sd2 = crow::json::load(sb2);
        if (sd2.has("winner") && sd2["winner"].t() == crow::json::type::String) {
            winner_str = "\"" + std::string(sd2["winner"].s()) + "\"";
        }
        if (sd2.has("gameOver") && sd2["gameOver"].b()) break;
    }

    auto [hs, hb] = call_api("/games/" + gid + "/history", "GET");

    ensure_output_dir();
    auto hist_data = crow::json::load(hb);
    std::string shots_str = "[]";
    if (hist_data && hist_data.has("history")) {
        crow::json::wvalue::list shots_arr;
        auto& hist = hist_data["history"];
        for (std::size_t i = 0; i < hist.size(); ++i) {
            crow::json::wvalue entry;
            entry["shooterId"] = std::string(hist[i]["shooterId"].s());
            entry["row"] = static_cast<int>(hist[i]["row"].i());
            entry["col"] = static_cast<int>(hist[i]["col"].i());
            entry["result"] = std::string(hist[i]["result"].s());
            shots_arr.push_back(std::move(entry));
        }
        crow::json::wvalue shots_w;
        shots_w = std::move(shots_arr);
        shots_str = shots_w.dump();
    }

    std::string summary = "{\"gameId\":\"" + gid + "\",\"winner\":" + winner_str + ",\"shots\":" + shots_str + "}";
    write_file("/app/output/game_summary.json", summary);
    std::cout << summary << std::endl;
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

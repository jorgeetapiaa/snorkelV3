#include <httplib.h>
#include <nlohmann/json.hpp>

#include <cstdlib>
#include <string>

using json = nlohmann::json;

namespace {

void set_cors(httplib::Response& res) {
    res.set_header("Access-Control-Allow-Origin", "*");
    res.set_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
    res.set_header("Access-Control-Allow-Headers", "Content-Type");
}

void json_response(httplib::Response& res, int status, const json& body) {
    set_cors(res);
    res.status = status;
    res.set_content(body.dump(), "application/json");
}

int read_port() {
    const char* raw = std::getenv("PORT");
    if (!raw) return 5000;
    try { return std::stoi(raw); } catch (...) { return 5000; }
}

}  // namespace

int main() {
    httplib::Server svr;

    svr.Get("/health", [](const httplib::Request&, httplib::Response& res) {
        json_response(res, 200, {{"status", "ok"}});
    });

    svr.Options(R"(.*)", [](const httplib::Request&, httplib::Response& res) {
        set_cors(res);
        res.status = 204;
    });

    svr.set_error_handler([](const httplib::Request&, httplib::Response& res) {
        json body = {{"error", "Not found"}};
        res.set_content(body.dump(), "application/json");
        set_cors(res);
    });

    svr.listen("0.0.0.0", read_port());
    return 0;
}

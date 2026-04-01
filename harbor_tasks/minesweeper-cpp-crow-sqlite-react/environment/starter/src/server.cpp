#define CROW_MAIN
#include <crow.h>

#include <cstdlib>
#include <string>

namespace {

crow::response json_response(int status_code, const crow::json::wvalue& payload) {
    crow::response response(status_code);
    response.set_header("Content-Type", "application/json");
    response.write(payload.dump());
    return response;
}

int read_port() {
    const char* raw_port = std::getenv("PORT");
    if (raw_port == nullptr) {
        return 5000;
    }

    try {
        return std::stoi(raw_port);
    } catch (...) {
        return 5000;
    }
}

}  // namespace

int main() {
    crow::SimpleApp app;

    CROW_ROUTE(app, "/health")([] {
        crow::json::wvalue body;
        body["status"] = "ok";
        return json_response(200, body);
    });

    CROW_ROUTE(app, "/")([] {
        crow::json::wvalue body;
        body["error"] = "Not found";
        return json_response(404, body);
    });

    CROW_ROUTE(app, "/<path>")([](const std::string&) {
        crow::json::wvalue body;
        body["error"] = "Not found";
        return json_response(404, body);
    });

    app.loglevel(crow::LogLevel::Warning);
    app.port(read_port()).bindaddr("0.0.0.0").multithreaded().run();
    return 0;
}

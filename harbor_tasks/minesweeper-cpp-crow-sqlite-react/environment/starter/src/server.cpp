#include "crow.h"
#include <cstdlib>

int main() {
    crow::SimpleApp app;

    CROW_ROUTE(app, "/health")
    ([]() {
        crow::json::wvalue res;
        res["status"] = "ok";
        return crow::response(200, res);
    });

    CROW_CATCHALL_ROUTE(app)
    ([]() {
        crow::json::wvalue res;
        res["error"] = "Not found";
        return crow::response(404, res);
    });

    const char* port_env = std::getenv("PORT");
    int port = port_env ? std::atoi(port_env) : 5000;
    app.bindaddr("0.0.0.0").port(port).run();

    return 0;
}

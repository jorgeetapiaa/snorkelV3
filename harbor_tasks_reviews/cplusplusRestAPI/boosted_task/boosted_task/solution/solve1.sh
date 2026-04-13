#!/bin/bash
set -euo pipefail
# Milestone 1: compile server with health endpoint + auth + GET/POST /books
# (includes all M2 endpoints: full CRUD, PATCH, genre filter, pagination, year validation)

cat > /app/main.cpp << 'MAIN_EOF'
#define CROW_MAIN
#include "crow.h"
#include <nlohmann/json.hpp>
#include <map>
#include <mutex>
#include <string>
#include <optional>
#include <cstdlib>

using json = nlohmann::json;

static const std::string AUTH_TOKEN = "secret-token-2024";

struct Book {
    int id;
    std::string title;
    std::string author;
    int year;
    std::string genre;

    json to_json() const {
        return {{"id", id}, {"title", title}, {"author", author}, {"year", year}, {"genre", genre}};
    }
};

class BookStore {
public:
    std::map<int, Book> books;
    int next_id = 1;
    std::mutex mtx;

    std::optional<Book> find(int id) {
        auto it = books.find(id);
        if (it == books.end()) return std::nullopt;
        return it->second;
    }

    Book create(const std::string& title, const std::string& author, int year, const std::string& genre) {
        std::lock_guard<std::mutex> lock(mtx);
        Book b{next_id++, title, author, year, genre};
        books[b.id] = b;
        return b;
    }

    bool update(int id, const std::string& title, const std::string& author, int year, const std::string& genre) {
        std::lock_guard<std::mutex> lock(mtx);
        auto it = books.find(id);
        if (it == books.end()) return false;
        it->second = {id, title, author, year, genre};
        return true;
    }

    bool remove(int id) {
        std::lock_guard<std::mutex> lock(mtx);
        return books.erase(id) > 0;
    }

    std::vector<Book> list(const std::string& genre_filter = "") const {
        std::vector<Book> result;
        for (auto& [id, b] : books) {
            if (genre_filter.empty() || b.genre == genre_filter) result.push_back(b);
        }
        return result;
    }
};

bool check_auth(const crow::request& req) {
    auto auth = req.get_header_value("Authorization");
    if (auth.empty()) return false;
    std::string expected = "Bearer " + AUTH_TOKEN;
    return auth == expected;
}

bool has_fields(const json& j) {
    return j.contains("title") && j.contains("author") && j.contains("year") && j.contains("genre")
        && j["title"].is_string() && j["author"].is_string()
        && j["year"].is_number_integer() && j["genre"].is_string();
}

bool has_valid_year(const json& j) {
    if (!j.contains("year") || !j["year"].is_number_integer()) return false;
    int y = j["year"];
    return y >= 1000 && y <= 2100;
}

int main() {
    crow::SimpleApp app;
    BookStore store;

    CROW_ROUTE(app, "/health").methods(crow::HTTPMethod::GET)([](const crow::request&) {
        crow::response res(200, json{{"status", "ok"}}.dump());
        res.set_header("Content-Type", "application/json");
        return res;
    });

    CROW_ROUTE(app, "/books").methods(crow::HTTPMethod::GET)([&](const crow::request& req) {
        if (!check_auth(req)) {
            crow::response res(401, json{{"error", "Unauthorized"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        std::string genre = req.url_params.get("genre") ? req.url_params.get("genre") : "";
        auto all_books = store.list(genre);
        int total = (int)all_books.size();

        std::vector<Book> result_books;
        const char* limit_param = req.url_params.get("limit");
        if (limit_param) {
            int limit = std::atoi(limit_param);
            if (limit <= 0) limit = 10;
            int page = 1;
            const char* page_param = req.url_params.get("page");
            if (page_param) page = std::atoi(page_param);
            if (page < 1) page = 1;
            int start = (page - 1) * limit;
            for (int i = start; i < start + limit && i < (int)all_books.size(); i++) {
                result_books.push_back(all_books[i]);
            }
        } else {
            result_books = all_books;
        }

        json arr = json::array();
        for (auto& b : result_books) arr.push_back(b.to_json());
        crow::response res(200, arr.dump());
        res.set_header("Content-Type", "application/json");
        res.set_header("X-Total-Count", std::to_string(total));
        return res;
    });

    CROW_ROUTE(app, "/books").methods(crow::HTTPMethod::POST)([&](const crow::request& req) {
        if (!check_auth(req)) {
            crow::response res(401, json{{"error", "Unauthorized"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        json body;
        try { body = json::parse(req.body); } catch (...) {
            crow::response res(400, json{{"error", "Missing required fields"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        if (!has_fields(body)) {
            crow::response res(400, json{{"error", "Missing required fields"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        if (!has_valid_year(body)) {
            crow::response res(400, json{{"error", "Invalid year"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        auto b = store.create(body["title"], body["author"], body["year"], body["genre"]);
        crow::response res(201, b.to_json().dump());
        res.set_header("Content-Type", "application/json");
        return res;
    });

    CROW_ROUTE(app, "/books/<int>").methods(crow::HTTPMethod::GET)([&](const crow::request& req, int id) {
        if (!check_auth(req)) {
            crow::response res(401, json{{"error", "Unauthorized"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        auto b = store.find(id);
        if (!b) {
            crow::response res(404, json{{"error", "Book not found"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        crow::response res(200, b->to_json().dump());
        res.set_header("Content-Type", "application/json");
        return res;
    });

    CROW_ROUTE(app, "/books/<int>").methods(crow::HTTPMethod::PUT)([&](const crow::request& req, int id) {
        if (!check_auth(req)) {
            crow::response res(401, json{{"error", "Unauthorized"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        json body;
        try { body = json::parse(req.body); } catch (...) {
            crow::response res(400, json{{"error", "Missing required fields"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        if (!has_fields(body)) {
            crow::response res(400, json{{"error", "Missing required fields"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        if (!has_valid_year(body)) {
            crow::response res(400, json{{"error", "Invalid year"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        bool ok = store.update(id, body["title"], body["author"], body["year"], body["genre"]);
        if (!ok) {
            crow::response res(404, json{{"error", "Book not found"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        crow::response res(200, store.find(id)->to_json().dump());
        res.set_header("Content-Type", "application/json");
        return res;
    });

    CROW_ROUTE(app, "/books/<int>").methods(crow::HTTPMethod::PATCH)([&](const crow::request& req, int id) {
        if (!check_auth(req)) {
            crow::response res(401, json{{"error", "Unauthorized"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        auto existing = store.find(id);
        if (!existing) {
            crow::response res(404, json{{"error", "Book not found"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        json body;
        try { body = json::parse(req.body); } catch (...) {
            crow::response res(400, json{{"error", "Invalid request body"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        std::string title = existing->title;
        std::string author = existing->author;
        int year = existing->year;
        std::string genre = existing->genre;

        if (body.contains("title") && body["title"].is_string()) title = body["title"];
        if (body.contains("author") && body["author"].is_string()) author = body["author"];
        if (body.contains("year")) {
            if (!body["year"].is_number_integer()) {
                crow::response res(400, json{{"error", "Invalid year"}}.dump());
                res.set_header("Content-Type", "application/json");
                return res;
            }
            int y = body["year"];
            if (y < 1000 || y > 2100) {
                crow::response res(400, json{{"error", "Invalid year"}}.dump());
                res.set_header("Content-Type", "application/json");
                return res;
            }
            year = y;
        }
        if (body.contains("genre") && body["genre"].is_string()) genre = body["genre"];

        store.update(id, title, author, year, genre);
        crow::response res(200, store.find(id)->to_json().dump());
        res.set_header("Content-Type", "application/json");
        return res;
    });

    CROW_ROUTE(app, "/books/<int>").methods(crow::HTTPMethod::DELETE)([&](const crow::request& req, int id) {
        if (!check_auth(req)) {
            crow::response res(401, json{{"error", "Unauthorized"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        bool ok = store.remove(id);
        if (!ok) {
            crow::response res(404, json{{"error", "Book not found"}}.dump());
            res.set_header("Content-Type", "application/json");
            return res;
        }
        crow::response res(200, json{{"message", "Book deleted"}}.dump());
        res.set_header("Content-Type", "application/json");
        return res;
    });

    app.port(8080).multithreaded().run();
    return 0;
}
MAIN_EOF

# Compile server
g++ -std=c++17 -O2 -o /app/server /app/main.cpp \
    -I/usr/local/include \
    -lboost_system -lssl -lcrypto -lz -lpthread

# Create launch wrapper
cat > /app/start.sh << 'START_EOF'
#!/bin/bash
exec /app/server
START_EOF
chmod +x /app/start.sh

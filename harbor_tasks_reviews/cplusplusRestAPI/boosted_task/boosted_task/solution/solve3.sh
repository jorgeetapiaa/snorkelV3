#!/bin/bash
set -euo pipefail
# Milestone 3: write and compile the standalone C++ unit test suite

mkdir -p /app/tests

cat > /app/tests/test_books.cpp << 'TEST_EOF'
#include <nlohmann/json.hpp>
#include <map>
#include <optional>
#include <string>
#include <vector>
#include <iostream>
#include <cassert>
#include <stdexcept>

using json = nlohmann::json;

// ── Inline BookStore (same logic as main.cpp, no HTTP) ─────────────────────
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

    std::optional<Book> find(int id) const {
        auto it = books.find(id);
        if (it == books.end()) return std::nullopt;
        return it->second;
    }

    Book create(const std::string& title, const std::string& author, int year, const std::string& genre) {
        Book b{next_id++, title, author, year, genre};
        books[b.id] = b;
        return b;
    }

    bool update(int id, const std::string& title, const std::string& author, int year, const std::string& genre) {
        auto it = books.find(id);
        if (it == books.end()) return false;
        it->second = {id, title, author, year, genre};
        return true;
    }

    bool remove(int id) {
        return books.erase(id) > 0;
    }

    std::vector<Book> list(const std::string& genre_filter = "") const {
        std::vector<Book> result;
        for (auto& [id, b] : books) {
            if (genre_filter.empty() || b.genre == genre_filter) result.push_back(b);
        }
        return result;
    }

    bool has_required(const json& j) const {
        return j.contains("title") && j.contains("author") && j.contains("year") && j.contains("genre")
            && j["title"].is_string() && j["author"].is_string()
            && j["year"].is_number_integer() && j["genre"].is_string();
    }

    bool is_empty() const { return books.empty(); }
};

// ── Test runner ────────────────────────────────────────────────────────────
static int tests_run = 0;
static int tests_passed = 0;

#define RUN_TEST(name) do { \
    tests_run++; \
    try { \
        name(); \
        tests_passed++; \
        std::cout << "  PASS: " #name "\n"; \
    } catch (const std::exception& e) { \
        std::cout << "  FAIL: " #name " => " << e.what() << "\n"; \
    } \
} while(0)

#define ASSERT_EQ(a, b) do { if ((a) != (b)) throw std::runtime_error("Expected " #a " == " #b); } while(0)
#define ASSERT_TRUE(x) do { if (!(x)) throw std::runtime_error("Expected true: " #x); } while(0)
#define ASSERT_FALSE(x) do { if (x) throw std::runtime_error("Expected false: " #x); } while(0)

// ── Tests ──────────────────────────────────────────────────────────────────

void test_store_empty_on_init() {
    BookStore s;
    ASSERT_TRUE(s.is_empty());
    ASSERT_EQ(s.list().size(), (size_t)0);
}

void test_create_auto_increments_id_from_1() {
    BookStore s;
    auto b1 = s.create("Book A", "Author A", 2020, "Fiction");
    ASSERT_EQ(b1.id, 1);
    auto b2 = s.create("Book B", "Author B", 2021, "Non-Fiction");
    ASSERT_EQ(b2.id, 2);
}

void test_create_stores_correct_fields() {
    BookStore s;
    auto b = s.create("Clean Code", "Robert Martin", 2008, "Programming");
    ASSERT_EQ(b.title, std::string("Clean Code"));
    ASSERT_EQ(b.author, std::string("Robert Martin"));
    ASSERT_EQ(b.year, 2008);
    ASSERT_EQ(b.genre, std::string("Programming"));
}

void test_find_returns_existing_book() {
    BookStore s;
    auto created = s.create("Dune", "Frank Herbert", 1965, "Science Fiction");
    auto found = s.find(created.id);
    ASSERT_TRUE(found.has_value());
    ASSERT_EQ(found->title, std::string("Dune"));
}

void test_find_returns_nullopt_for_missing_id() {
    BookStore s;
    auto result = s.find(999);
    ASSERT_FALSE(result.has_value());
}

void test_filter_by_genre() {
    BookStore s;
    s.create("A", "X", 2000, "Fiction");
    s.create("B", "Y", 2001, "Non-Fiction");
    s.create("C", "Z", 2002, "Fiction");
    auto fiction = s.list("Fiction");
    ASSERT_EQ(fiction.size(), (size_t)2);
    auto nonfiction = s.list("Non-Fiction");
    ASSERT_EQ(nonfiction.size(), (size_t)1);
}

void test_update_book() {
    BookStore s;
    auto b = s.create("Old Title", "Old Author", 1990, "Old Genre");
    bool ok = s.update(b.id, "New Title", "New Author", 2024, "New Genre");
    ASSERT_TRUE(ok);
    auto updated = s.find(b.id);
    ASSERT_EQ(updated->title, std::string("New Title"));
    ASSERT_EQ(updated->year, 2024);
}

void test_delete_book() {
    BookStore s;
    auto b = s.create("Temp", "Auth", 1999, "Drama");
    bool ok = s.remove(b.id);
    ASSERT_TRUE(ok);
    ASSERT_FALSE(s.find(b.id).has_value());
}

void test_field_validation_missing_title() {
    BookStore s;
    json j = {{"author", "X"}, {"year", 2000}, {"genre", "Fiction"}};
    ASSERT_FALSE(s.has_required(j));
}

void test_field_validation_all_present() {
    BookStore s;
    json j = {{"title", "T"}, {"author", "A"}, {"year", 2000}, {"genre", "G"}};
    ASSERT_TRUE(s.has_required(j));
}

int main() {
    std::cout << "Running book store unit tests...\n";
    RUN_TEST(test_store_empty_on_init);
    RUN_TEST(test_create_auto_increments_id_from_1);
    RUN_TEST(test_create_stores_correct_fields);
    RUN_TEST(test_find_returns_existing_book);
    RUN_TEST(test_find_returns_nullopt_for_missing_id);
    RUN_TEST(test_filter_by_genre);
    RUN_TEST(test_update_book);
    RUN_TEST(test_delete_book);
    RUN_TEST(test_field_validation_missing_title);
    RUN_TEST(test_field_validation_all_present);

    std::cout << "\n" << tests_passed << " tests passed";
    if (tests_passed < tests_run) {
        std::cout << " / " << tests_run << " total\n";
        return 1;
    }
    std::cout << "\n";
    return 0;
}
TEST_EOF

# Compile unit tests
g++ -std=c++17 -O2 -o /app/tests/run_tests /app/tests/test_books.cpp \
    -I/usr/local/include

#include <fstream>
#include <filesystem>

int main() {
    std::filesystem::create_directories("/app/output");
    std::ofstream out("/app/output/demo_result.json");
    out << R"({
  "gameId": "starter",
  "outcome": "lost",
  "moves": 1
})" << std::endl;
    return 0;
}

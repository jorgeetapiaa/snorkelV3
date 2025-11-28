#include <iostream>
#include <string>
#include <stdexcept>
#include <fstream>
#include <filesystem>

#include "/app/include/lexer.h"
#include "/app/include/parser.h"
#include "/app/include/astnodes.h"

static std::string readFile(const std::string& path) {
    std::ifstream file(path);
    if (!file) {
        throw std::runtime_error("Failed to open file: " + path);
    }

    return std::string(
        (std::istreambuf_iterator<char>(file)),
        std::istreambuf_iterator<char>()
    );
}

int main(int argc, char** argv) {
    if (argc < 3) {
        std::cerr << "Usage:\n"
                  << "  sslang --test-declaration <file.ssl>\n"
                  << "  sslang --test-expression <file.ssl>\n"
                  << "  sslang --test-statement <file.ssl>\n"
                  << "  sslang --test-function <file.ssl>\n"
                  << "  sslang --test-program <file.ssl>\n";
        return 1;
    }

    std::string mode = argv[1];
    std::string filename = argv[2];

    try {
        // Read the file content for all modes
        std::string fileContent = readFile(filename);
        Lexer lexer(fileContent.data(), fileContent.data() + fileContent.size());
        Parser parser(lexer);

        if (mode == "--test-program") {
            auto program = parser.parseProgram();
            std::cout << program->toString() << std::endl;
        }
        else if (mode == "--test-declaration") {
            while (true) {
                try {
                    auto stmt = parser.parseDeclaration();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing declaration: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-function") {
            while (true) {
                try {
                    auto stmt = parser.parseFunction();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing function: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-statement") {
            while (true) {
                try {
                    auto stmt = parser.parseStatement();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing statement: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-expression") {
            while (true) {
                try {
                    auto stmt = parser.parseExpression();
                    if (!stmt) break;  // no more statements
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;  // stop gracefully at EOF
                    } else {
                        std::cerr << "Error parsing expression: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else if (mode == "--test-array") {
            while (true) {
                try {
                    auto stmt = parser.parseDeclaration();
                    if (!stmt) break;
                    std::cout << stmt->toString() << std::endl;
                }
                catch (const std::exception& e) {
                    std::string msg = e.what();
                    if (msg.find("Unexpected end of file") != std::string::npos) {
                        break;
                    } else {
                        std::cerr << "Error parsing array: " << msg << std::endl;
                        return 1;
                    }
                }
            }
        }
        else {
            std::cerr << "Unknown mode: " << mode << std::endl;
            return 1;
        }
    }
    catch (const std::runtime_error& e) {
        std::cout << std::string("Error: ") + e.what() << std::endl;
        return 0; // Return success so golden output can match
    }
    catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }

    return 0;
}

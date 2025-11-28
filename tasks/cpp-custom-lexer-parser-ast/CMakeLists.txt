cmake_minimum_required(VERSION 3.23)
project(SSLang)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Headers live in include/
include_directories(${PROJECT_SOURCE_DIR}/include)

# Main executable with absolute paths
add_executable(sslang
    /app/src/main.cpp
    /app/src/lexer.cpp
    /app/src/parser.cpp
    /app/src/ast.cpp
)
cmake_minimum_required(VERSION 3.16)
project(dpalloc LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(nlohmann_json REQUIRED)

add_executable(
    dpalloc
    src/main.cpp
    src/ingest.cpp
    src/engine.cpp
    src/report.cpp
)

target_include_directories(dpalloc PRIVATE include)
target_link_libraries(dpalloc PRIVATE nlohmann_json::nlohmann_json)

install(TARGETS dpalloc DESTINATION bin)

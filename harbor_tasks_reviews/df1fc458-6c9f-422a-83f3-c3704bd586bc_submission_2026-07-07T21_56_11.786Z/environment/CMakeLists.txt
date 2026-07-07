cmake_minimum_required(VERSION 3.25)
project(radiocal C)
# The canonical GCC image may contain a static /usr/local libcurl without its transitive link libraries.
# Ignore that prefix so CMake uses the Conan or Debian curl package instead.
list(APPEND CMAKE_IGNORE_PREFIX_PATH "/usr/local")
list(APPEND CMAKE_IGNORE_PATH "/usr/local/lib" "/usr/local/include")
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

find_package(CURL QUIET)
find_package(SQLite3 QUIET)
find_package(GSL QUIET)
find_package(toml11 QUIET)

add_executable(radiocal-run
    src/main.c
    src/config.c
    src/api.c
    src/analysis.c
    src/db.c
    src/state.c
    src/util.c
)

target_include_directories(radiocal-run PRIVATE src)
if(CURL_FOUND)
  target_link_libraries(radiocal-run PRIVATE CURL::libcurl)
else()
  target_link_libraries(radiocal-run PRIVATE curl)
endif()
if(SQLite3_FOUND)
  target_link_libraries(radiocal-run PRIVATE SQLite::SQLite3)
else()
  target_link_libraries(radiocal-run PRIVATE sqlite3)
endif()
if(GSL_FOUND)
  target_link_libraries(radiocal-run PRIVATE GSL::gsl GSL::gslcblas)
endif()
target_link_libraries(radiocal-run PRIVATE m)

target_compile_options(radiocal-run PRIVATE -Wall -Wextra -Wpedantic)

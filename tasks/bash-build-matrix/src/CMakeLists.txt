cmake_minimum_required(VERSION 3.10)
project(TestProject C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 14)

# Sanitizer options
option(ENABLE_ASAN "Enable AddressSanitizer" OFF)
option(ENABLE_UBSAN "Enable UndefinedBehaviorSanitizer" OFF)
option(ENABLE_COVERAGE "Enable coverage" OFF)

# Validate sanitizer flags - ASAN and UBSAN cannot be used together
if(ENABLE_ASAN AND ENABLE_UBSAN)
    message(WARNING "Both ENABLE_ASAN and ENABLE_UBSAN are enabled. Preferring ASAN and disabling UBSAN.")
    set(ENABLE_UBSAN OFF CACHE BOOL "Enable UndefinedBehaviorSanitizer" FORCE)
endif()

# Add source files
add_library(math_lib STATIC math.c)
add_executable(calculator calculator.c)
add_executable(math_overflow_tests math_overflow_tests.c)
target_link_libraries(calculator math_lib)
target_link_libraries(math_overflow_tests math_lib)

# Coverage flags (gcc only)
if(ENABLE_COVERAGE AND CMAKE_C_COMPILER_ID STREQUAL "GNU")
    target_compile_options(math_lib PRIVATE --coverage -fprofile-arcs -ftest-coverage)
    target_compile_options(calculator PRIVATE --coverage -fprofile-arcs -ftest-coverage)
    target_compile_options(math_overflow_tests PRIVATE --coverage -fprofile-arcs -ftest-coverage)
    target_link_options(math_lib PRIVATE --coverage)
    target_link_options(calculator PRIVATE --coverage)
    target_link_options(math_overflow_tests PRIVATE --coverage)
endif()

# ASan flags
if(ENABLE_ASAN AND CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(math_lib PRIVATE -fsanitize=address -g -O1)
    target_compile_options(calculator PRIVATE -fsanitize=address -g -O1)
    target_compile_options(math_overflow_tests PRIVATE -fsanitize=address -g -O1)
    target_link_options(math_lib PRIVATE -fsanitize=address)
    target_link_options(calculator PRIVATE -fsanitize=address)
    target_link_options(math_overflow_tests PRIVATE -fsanitize=address)
endif()

# UBSan flags
if(ENABLE_UBSAN AND CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(math_lib PRIVATE -fsanitize=undefined -g -O1)
    target_compile_options(calculator PRIVATE -fsanitize=undefined -g -O1)
    target_compile_options(math_overflow_tests PRIVATE -fsanitize=undefined -g -O1)
    target_link_options(math_lib PRIVATE -fsanitize=undefined)
    target_link_options(calculator PRIVATE -fsanitize=undefined)
    target_link_options(math_overflow_tests PRIVATE -fsanitize=undefined)
endif()

# Enable testing
enable_testing()

# Add tests - use generator expression to explicitly resolve executable path
# This ensures CMake finds the calculator executable regardless of build configuration
add_test(NAME test_addition COMMAND $<TARGET_FILE:calculator> 5 3 +)
add_test(NAME test_subtraction COMMAND $<TARGET_FILE:calculator> 10 4 -)
add_test(NAME test_multiplication COMMAND $<TARGET_FILE:calculator> 6 7 *)
add_test(NAME test_division COMMAND $<TARGET_FILE:calculator> 20 4 /)
add_test(NAME test_math_overflow COMMAND $<TARGET_FILE:math_overflow_tests>)

# Set test properties with expected output patterns
# WORKING_DIRECTORY is set to ${CMAKE_CURRENT_BINARY_DIR} to ensure
# tests run from the build directory where the calculator executable is located
set_tests_properties(test_addition PROPERTIES 
    PASS_REGULAR_EXPRESSION "8"
    TIMEOUT 10
    WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
)
set_tests_properties(test_subtraction PROPERTIES 
    PASS_REGULAR_EXPRESSION "6"
    TIMEOUT 10
    WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
)
set_tests_properties(test_multiplication PROPERTIES 
    PASS_REGULAR_EXPRESSION "42"
    TIMEOUT 10
    WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
)
set_tests_properties(test_division PROPERTIES 
    PASS_REGULAR_EXPRESSION "5"
    TIMEOUT 10
    WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
)
set_tests_properties(test_math_overflow PROPERTIES
    TIMEOUT 10
    WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
)

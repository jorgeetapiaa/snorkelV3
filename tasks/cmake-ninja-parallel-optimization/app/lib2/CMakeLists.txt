add_library(lib2 STATIC
    src1.cpp
    src2.cpp
    src3.cpp
    src4.cpp
)

target_include_directories(lib2 PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})


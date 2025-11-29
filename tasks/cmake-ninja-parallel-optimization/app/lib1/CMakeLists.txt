add_library(lib1 STATIC
    src1.cpp
    src2.cpp
    src3.cpp
    src4.cpp
    src5.cpp
)

target_include_directories(lib1 PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})


#include <iostream>
#include "lib1.h"

int main() {
    std::cout << "App2: Using lib1 only\n";
    std::cout << "lib1::add(7, 8) = " << lib1::add(7, 8) << "\n";
    std::cout << "lib1::factorial(5) = " << lib1::factorial(5) << "\n";
    std::cout << "lib1::compute(10) = " << lib1::compute(10) << "\n";
    return 0;
}


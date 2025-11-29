#include <iostream>
#include "lib1.h"
#include "lib2.h"

int main() {
    std::cout << "App1: Using lib1 and lib2\n";
    std::cout << "lib1::add(5, 3) = " << lib1::add(5, 3) << "\n";
    std::cout << "lib1::multiply(4, 6) = " << lib1::multiply(4, 6) << "\n";
    std::cout << "lib2::subtract(10, 4) = " << lib2::subtract(10, 4) << "\n";
    std::cout << "lib2::divide(20, 5) = " << lib2::divide(20, 5) << "\n";
    std::cout << "lib1::fibonacci(10) = " << lib1::fibonacci(10) << "\n";
    std::cout << "lib2::gcd(48, 18) = " << lib2::gcd(48, 18) << "\n";
    return 0;
}


#include "lib1.h"
#include <cmath>

namespace lib1 {
    double compute(int value) {
        double result = 0.0;
        for (int i = 0; i < value; ++i) {
            result += std::sqrt(static_cast<double>(i + 1));
        }
        return result;
    }
}


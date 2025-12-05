#include <errno.h>
#include <limits.h>
#include <stddef.h>
#include "math.h"

int math_add(int a, int b) {
    if ((b > 0 && a > INT_MAX - b) || (b < 0 && a < INT_MIN - b)) {
        errno = ERANGE;
        return 0;
    }
    return a + b;
}

int math_subtract(int a, int b) {
    if ((b > 0 && a < INT_MIN + b) || (b < 0 && a > INT_MAX + b)) {
        errno = ERANGE;
        return 0;
    }
    return a - b;
}

/**
 * Multiplies two integers with overflow detection.
 *
 * On overflow, the function sets errno to ERANGE and returns 0.
 */
int math_multiply(int a, int b) {
    long long product = (long long)a * (long long)b;
    if (product > INT_MAX || product < INT_MIN) {
        errno = ERANGE;
        return 0;
    }
    return (int)product;
}

/**
 * Divides two integers with error reporting via errno.
 *
 * Returns the quotient on success. For invalid operations the function returns
 * 0 and sets errno as follows:
 *  - EDOM: division by zero
 *  - ERANGE: INT_MIN / -1 overflow
 */
int math_divide(int a, int b) {
    if (b == 0) {
        errno = EDOM;
        return 0;
    }
    if (a == INT_MIN && b == -1) {
        errno = ERANGE;
        return 0;
    }
    return a / b;
}

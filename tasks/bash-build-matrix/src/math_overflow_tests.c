#include <assert.h>
#include <errno.h>
#include <limits.h>
#include <stddef.h>
#include "math.h"

static void test_math_add_overflow(void) {
    errno = 0;
    int result = math_add(INT_MAX, 1);
    assert(result == 0);
    assert(errno == ERANGE);
}

static void test_math_add_success(void) {
    errno = 0;
    int result = math_add(10, -2);
    assert(result == 8);
    assert(errno == 0);
}

static void test_math_multiply_overflow(void) {
    errno = 0;
    int result = math_multiply(INT_MAX, 2);
    assert(result == 0);
    assert(errno == ERANGE);
}

static void test_math_multiply_success(void) {
    errno = 0;
    int result = math_multiply(7, 6);
    assert(result == 42);
    assert(errno == 0);
}

static void test_math_divide_by_zero(void) {
    errno = 0;
    int result = math_divide(5, 0);
    assert(result == 0);
    assert(errno == EDOM);
}

static void test_math_divide_overflow(void) {
    errno = 0;
    int result = math_divide(INT_MIN, -1);
    assert(result == 0);
    assert(errno == ERANGE);
}

static void test_math_divide_success(void) {
    errno = 0;
    int result = math_divide(21, 7);
    assert(result == 3);
    assert(errno == 0);
}

int main(void) {
    test_math_add_overflow();
    test_math_add_success();
    test_math_multiply_overflow();
    test_math_multiply_success();
    test_math_divide_by_zero();
    test_math_divide_overflow();
    test_math_divide_success();
    return 0;
}


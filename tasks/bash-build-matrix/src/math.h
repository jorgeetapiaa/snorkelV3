#ifndef TASKS_BASH_BUILD_MATRIX_SRC_MATH_H
#define TASKS_BASH_BUILD_MATRIX_SRC_MATH_H

int math_add(int a, int b);
int math_subtract(int a, int b);
int math_multiply(int a, int b);
/**
 * Divides two integers with error reporting via errno.
 *
 * On success errno is left unchanged and the quotient is returned.
 * If b == 0, errno is set to EDOM and 0 is returned.
 * If a == INT_MIN and b == -1, errno is set to ERANGE and 0 is returned to
 * avoid signed integer overflow.
 */
int math_divide(int a, int b);

#endif /* TASKS_BASH_BUILD_MATRIX_SRC_MATH_H */

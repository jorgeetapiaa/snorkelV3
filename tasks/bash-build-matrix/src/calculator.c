#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include "math.h"

static int parse_int_arg(const char *label, const char *value) {
    errno = 0;
    char *endptr = NULL;
    long parsed = strtol(value, &endptr, 10);

    if (value == endptr) {
        fprintf(stderr, "Invalid %s '%s': expected integer input\n", label, value);
        exit(1);
    }

    if (*endptr != '\0') {
        fprintf(stderr, "Invalid %s '%s': unexpected trailing characters\n", label, value);
        exit(1);
    }

    if (errno == ERANGE || parsed < INT_MIN || parsed > INT_MAX) {
        fprintf(stderr, "Invalid %s '%s': value out of range\n", label, value);
        exit(1);
    }

    return (int)parsed;
}

int main(int argc, char *argv[]) {
    if (argc != 4) {
        fprintf(stderr, "Usage: %s <num1> <num2> <operation>\n", argv[0]);
        return 1;
    }

    int a = parse_int_arg("num1", argv[1]);
    int b = parse_int_arg("num2", argv[2]);

    const char *operation = argv[3];
    if (operation[0] == '\0' || operation[1] != '\0') {
        fprintf(stderr, "Invalid operation '%s': expected single character (+, -, *, /)\n", operation);
        return 1;
    }

    char op = operation[0];
    int result = 0;

    switch (op) {
        case '+':
            errno = 0;
            result = math_add(a, b);
            if (errno == ERANGE) {
                fprintf(stderr, "Addition overflow\n");
                return 1;
            }
            break;
        case '-':
            result = math_subtract(a, b);
            break;
        case '*':
            result = math_multiply(a, b);
            break;
        case '/':
            errno = 0;
            result = math_divide(a, b);
            if (errno == EDOM) {
                fprintf(stderr, "Division by zero\n");
                return 1;
            }
            if (errno == ERANGE) {
                fprintf(stderr, "Division overflow\n");
                return 1;
            }
            if (errno != 0) {
                perror("Division error");
                return 1;
            }
            break;
        default:
            fprintf(stderr, "Unknown operation: %c\n", op);
            return 1;
    }

    printf("%d\n", result);
    return 0;
}

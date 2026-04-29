#ifndef TEST_HARNESS_H
#define TEST_HARNESS_H

#include <stdio.h>
#include <stdlib.h>

extern int g_tests_run;
extern int g_tests_failed;
extern const char* g_current_case;

#define ASSERT_TRUE(cond)                                                  \
    do {                                                                   \
        if (!(cond)) {                                                     \
            fprintf(stderr, "FAIL [%s]: %s:%d  %s\n",                      \
                    g_current_case, __FILE__, __LINE__, #cond);            \
            g_tests_failed++;                                              \
            return;                                                        \
        }                                                                  \
    } while (0)

#define ASSERT_EQ_INT(actual, expected)                                    \
    do {                                                                   \
        long _a = (long)(actual);                                          \
        long _e = (long)(expected);                                        \
        if (_a != _e) {                                                    \
            fprintf(stderr,                                                \
                    "FAIL [%s]: %s:%d  %s == %s expected %ld got %ld\n",   \
                    g_current_case, __FILE__, __LINE__,                    \
                    #actual, #expected, _e, _a);                           \
            g_tests_failed++;                                              \
            return;                                                        \
        }                                                                  \
    } while (0)

#define RUN_CASE(fn)                                                       \
    do {                                                                   \
        g_current_case = #fn;                                              \
        g_tests_run++;                                                     \
        fn();                                                              \
    } while (0)

#endif

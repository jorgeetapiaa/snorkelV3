/*
 * alloctest_all.c — runs all sub-tests and reports a summary
 *
 * This is the main entry point used by the verifier.
 * Exit 0 means all tests passed.
 * Exit 1 means one or more tests failed.
 *
 * Output format (one line per test):
 *   PASS <test_name>
 *   FAIL <test_name>: <reason>
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>

static const char *SUBTESTS[] = {
    "/app/bin/alloctest_basic",
    "/app/bin/alloctest_canary",
    "/app/bin/alloctest_leak",
    "/app/bin/alloctest_stats",
    "/app/bin/alloctest_threaded",
    NULL
};

int main(void)
{
    int overall = 0;

    for (int i = 0; SUBTESTS[i]; i++) {
        printf("--- Running %s ---\n", SUBTESTS[i]);
        fflush(stdout);
        int status;
        pid_t pid = fork();
        if (pid == 0) {
            execl(SUBTESTS[i], SUBTESTS[i], NULL);
            perror("execl");
            _exit(127);
        }
        waitpid(pid, &status, 0);
        int rc = WIFEXITED(status) ? WEXITSTATUS(status) : 1;
        if (rc != 0) {
            printf("SUITE FAIL: %s exited %d\n", SUBTESTS[i], rc);
            overall = 1;
        } else {
            printf("SUITE PASS: %s\n", SUBTESTS[i]);
        }
        fflush(stdout);
    }

    printf("\n%s\n", overall == 0 ? "ALL TESTS PASSED" : "SOME TESTS FAILED");
    return overall;
}

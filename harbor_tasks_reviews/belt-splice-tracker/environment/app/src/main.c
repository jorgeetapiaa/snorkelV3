#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Usage: splice-tracker <store|query|compute|report> [options]\n");
        return 1;
    }
    fprintf(stderr, "Subcommand '%s' not yet implemented.\n", argv[1]);
    return 1;
}

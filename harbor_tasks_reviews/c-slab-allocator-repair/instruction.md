# c-slab-allocator-repair

The custom slab allocator has multiple bugs spread across `/app/src` and `/app/include`. Build with `make` from `/app` (gcc, no external libs beyond pthreads). The test binaries in `/app/bin` cover allocation cycles, overflow detection, memory reclamation, statistics accuracy, and concurrent behavior — all fail.

Fix everything so `/app/bin/alloctest_all` exits 0. Patch the existing source files in-place — do not rewrite them from scratch. Do not modify files in `/app/testprograms/` or the `/app/Makefile`.

Note: `/app/bin/poolprobe` is a calibration tool available in the environment.

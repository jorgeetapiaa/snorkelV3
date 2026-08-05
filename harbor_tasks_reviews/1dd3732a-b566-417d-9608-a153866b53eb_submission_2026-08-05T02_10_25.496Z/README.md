# NetHack tight-passage routing

## Task rationale

This task uses the NetHack 3.7 source tree and asks for seven related movement predicates to be completed across `src/hack.c` and `src/mon.c`. Correctness depends on interpreting existing terrain flags, creature traits, inventory helpers, tool and armor APIs, and the separate direct-movement and route-planning call paths. The implementations must preserve several deliberately interacting distinctions: digging versus phasing, stone versus trees, hero versus monster loads, rigid versus flexible bodies, and ordinary levels versus Sokoban.

## Difficulty rationale

The latest completed ten-run evaluation of the same behavioral problem passed 2 of 5 GPT-5.5 runs and 3 of 5 Claude Opus 4.8 runs, for a 50% average pass rate and the `core` tier. The present verifier broadens behavioral coverage without changing the stated contracts. Failures arose from incomplete application of the rules across both production call paths and from subtle precedence and boundary cases, rather than from unavailable dependencies, flaky state, or hidden requirements. A fresh Terminus 3 evaluation should confirm the tier before final acceptance.

## Oracle approach

The deterministic oracle fills only the seven unfinished helpers. It uses NetHack's established terrain, creature, inventory, equipment, and Sokoban APIs, then rebuilds the existing project. It does not replace callers, alter fixtures, or bypass the verifier.

## Verification design

Pytest builds NetHack, links a verifier-owned C harness against the task's production objects, and exercises twenty named scenarios. The scenarios cover both values of each wall restriction, shaped stone walls, open-floor and special-mover Sokoban boulders, tunneling and phasing, tool/terrain matching, shields with two-handed tools, hero and monster diagonal flanks, flexible bodies, exact and excessive load, multiple carried objects, rock-thrower boulders, and failure-reason precedence. Assertions are behavioral; the verifier does not inspect source text or require one implementation form.

## Artifact mapping

The single artifact, `/app/nethack/`, is the completed source and build tree needed to compile and link the behavioral harness. Its landing parent is `/app`, which `tests/Dockerfile` creates explicitly before the artifact is transferred into the separate verifier image.

## Resources and image

Both images use the canonical digest-pinned Python 3.13 slim Bookworm base. The agent image supplies the native NetHack build toolchain plus the required terminal tools; the verifier image independently supplies its compiler, linker utilities, NetHack build dependencies, and exact pytest packages. Two CPUs, 8 GiB of memory, and 20 GiB of storage allow a full NetHack build and artifact transfer without requiring network access at run time.

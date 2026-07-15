# Correction Type
oracle_failure


# What is your analysis of the TBench task you downloaded above? (optional)
Valid as is: the task is valid without changes

I addressed them all, including the eval-flagged issue(s) and every other that surfaced during my audit.

Not fixable: the task is unfixable without modifying instructions or for some other reason

# Why is the task unfixable?
It is unfixable within oracle-correction scope because the Docker build fails before the oracle runs: the Dockerfile executes prepare-state.sh directly, but that script is stored 0644 (no exec bit), so the build exits 126, and nothing under solution/ can repair a build failure. Fixing it means making the tools/*.sh scripts executable or invoking them via bash in the Dockerfile/Makefile, which touches environment files and so needs pipeline approval or a handoff to the author.
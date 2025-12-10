FROM python:3.13-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    coreutils \
    grep \
    sed \
    gawk \
    findutils \
    && rm -rf /var/lib/apt/lists/*

RUN git config --global user.email "puzzle@terminal-bench.test" && \
    git config --global user.name "Puzzle Master" && \
    git config --global init.defaultBranch main

RUN mkdir -p /app/repo

RUN cd /app/repo && \
    git init --initial-branch=main && \
    echo "Initial content" > README.md && \
    git add README.md && \
    git commit -m "Initial commit" && \
    echo "Version 1.0 release" > release.txt && \
    git add release.txt && \
    git commit -m "Release v1.0" && \
    git tag -a v1.0 -m "Release version 1.0 - FRAGMENT[1]: THE HIDDEN" && \
    echo "Work in progress with FRAGMENT[2]: SECRETS LIE" > wip.txt && \
    git add wip.txt && \
    git stash push -m "Stashed work containing secret" && \
    echo "Temporary secret file" > secret_temp.txt && \
    git add secret_temp.txt && \
    git commit -m "Temporary commit - FRAGMENT[3]: IN FORGOTTEN" && \
    git reset --hard HEAD~1 && \
    echo "Orphaned data - FRAGMENT[4]: CORNERS OF" | git hash-object -w --stdin && \
    echo "Additional info" > info.txt && \
    git add info.txt && \
    git commit -m "Info commit" && \
    git notes add -m "Note content - FRAGMENT[5]: THE GIT HISTORY"

RUN rm -f /app/answer.txt

CMD ["/bin/bash"]
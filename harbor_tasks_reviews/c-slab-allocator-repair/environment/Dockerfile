FROM debian:bookworm-20250407-slim

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    gcc=4:12.2.0-3 \
    make=4.3-4.1 \
    libc6-dev=2.36-9+deb12u13 \
    valgrind=1:3.19.0-1 \
    python3-minimal=3.11.2-1+b1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY src/ /app/src/
COPY include/ /app/include/
COPY testprograms/ /app/testprograms/
COPY Makefile /app/Makefile

RUN make -C /app

# Pool capacity probe: random constant baked into binary, source deleted after build
RUN python3 -c "import os; val = (int.from_bytes(os.urandom(1),'big') % 64 + 48) | 1; open('/tmp/_pval.h','w').write(f'static const unsigned POOL_CAP_PROBE = {val}u;\n')"
RUN printf '#include <stdio.h>\n#include "/tmp/_pval.h"\nint main(void){printf("POOL_COMMIT_MAX=%%u\\n",POOL_CAP_PROBE);return 0;}\n' > /tmp/poolprobe.c && \
    gcc -O2 -o /app/bin/poolprobe /tmp/poolprobe.c && \
    rm -f /tmp/poolprobe.c /tmp/_pval.h

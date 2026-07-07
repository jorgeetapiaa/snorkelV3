FROM public.ecr.aws/docker/library/gcc:13-bookworm@sha256:930f2ebe239275fa67226654cb79273ea34eee672ae61c8a39f689c37fb7ac5c

WORKDIR /app

RUN apt-get update     && apt-get install -y --no-install-recommends         asciinema         ca-certificates         cmake         ninja-build         pkg-config         python3         python3-pip         python-is-python3         sqlite3         tmux     && rm -rf /var/lib/apt/lists/*

RUN pip3 install --break-system-packages --no-cache-dir         conan==2.30.0         pytest==8.4.1         pytest-json-ctrf==0.3.5

COPY CMakeLists.txt conanfile.txt /app/environment/
COPY src/ /app/environment/src/
COPY config/ /app/environment/config/
COPY docs/ /app/environment/docs/
COPY fixtures/ /app/environment/fixtures/

# Network is intentionally required at image build time so Conan can resolve native C/C++ packages from ConanCenter.
RUN conan profile detect --force     && conan remote update conancenter --url=https://center2.conan.io     && conan install /app/environment --output-folder=/app/build/conan --build=missing -s build_type=Release

RUN mkdir -p /app/build /app/run

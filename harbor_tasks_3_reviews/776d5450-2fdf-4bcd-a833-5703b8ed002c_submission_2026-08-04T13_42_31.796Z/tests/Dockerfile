# Verifier image, built and run SEPARATELY from the agent environment. The verifier
# sees only the paths declared in task.toml `artifacts`; their parent directories must
# exist here or every trial reads as a test bug.
#
# THE TESTS MUST BE COPIED IN. In separate-verifier mode harbor runs the verifier with
# skip_tests_upload=True ("the verifier image already owns /tests/test.sh", harbor
# verifier.py), so nothing is mounted at trial time: an image without the test files
# fails EVERY run with RewardFileNotFoundError and a verifier stdout reading
# "/tests/test.sh: No such file or directory". Verified against harbor 0.7.0 source and
# a live oracle run, 2026-08-02. The build context is this tests/ directory, so COPY
# paths are relative to it.
#
# The Go toolchain is taken from the digest-pinned golang image rather than a network
# download, so both stages stay pinned and the rebuild test needs no network at all.
FROM public.ecr.aws/docker/library/golang:1.24-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac AS gotool

FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

ENV DEBIAN_FRONTEND=noninteractive

# All verifier tooling baked at build time; nothing is installed at trial time.
RUN pip install --no-cache-dir pytest==8.3.4 pytest-json-ctrf==0.3.5

COPY --from=gotool /usr/local/go /usr/local/go
ENV PATH=/usr/local/go/bin:$PATH

# Parent directories for every declared artifact, plus the reward/report location.
RUN mkdir -p /logs/verifier /app

# The tests themselves, the sealed truth, the holdout roster, and the verifier's own
# byte-identical copy of the reference set the rebuilt tool calibrates from.
COPY test_outputs.py test.sh /tests/
COPY fixtures/ /tests/fixtures/
COPY holdout/ /tests/holdout/
COPY reference/ /tests/reference/

WORKDIR /tests

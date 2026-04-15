FROM python:3.13.11-slim-bookworm@sha256:20080e807bfc404f8450b185cf0fc95d553462673598549613735f70a5b4d5d0

WORKDIR /app

COPY app/ /app/
COPY ui/ /ui/

# Python test dependencies are installed at test time via uvx in tests/test.sh.
# No pip install is required here.

CMD ["bash"]

FROM python:3.13-slim-bookworm@sha256:061b6e52a07ab675f0e4a9428c5a8ee6bed996983427f4691f6bebf29c56d9dc

WORKDIR /app/project

RUN pip install --no-cache-dir numpy==2.2.4 scipy==1.15.2

COPY cli.py /app/project/cli.py
COPY sparse_convert.py /app/project/sparse_convert.py
COPY analysis.py /app/project/analysis.py
COPY benchmark.py /app/project/benchmark.py
COPY stats.py /app/project/stats.py
COPY mm_parser.py /app/project/mm_parser.py
COPY spmv.py /app/project/spmv.py
COPY config.py /app/project/config.py
COPY validation.py /app/project/validation.py
COPY errors.py /app/project/errors.py
COPY utils.py /app/project/utils.py
COPY display.py /app/project/display.py
COPY generators.py /app/project/generators.py
COPY compare.py /app/project/compare.py
COPY report.py /app/project/report.py
COPY io_utils.py /app/project/io_utils.py
COPY timing.py /app/project/timing.py
COPY matrices/ /app/project/matrices/
COPY generate_matrices.py /tmp/generate_matrices.py

RUN python3 /tmp/generate_matrices.py && rm /tmp/generate_matrices.py

RUN mkdir -p /app/project/results

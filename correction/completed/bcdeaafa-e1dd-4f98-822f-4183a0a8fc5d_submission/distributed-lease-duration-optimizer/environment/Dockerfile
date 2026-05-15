FROM python:3.13-slim-bookworm@sha256:386df64585134ba00b1d5e307acb1e72f33e9e87dbbb00aad9b8f24dbb51db72

WORKDIR /app

COPY task_file /app/task_file

RUN mkdir -p /app/task_file/output_data

RUN chmod -R 755 /app

CMD ["/bin/bash"]

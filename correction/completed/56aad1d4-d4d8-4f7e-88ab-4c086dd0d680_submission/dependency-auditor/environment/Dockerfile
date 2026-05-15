FROM python:3.13-slim-bookworm@sha256:386df64585134ba00b1d5e307acb1e72f33e9e87dbbb00aad9b8f24dbb51db72

WORKDIR /app

# Create output directory
RUN mkdir -p /app/output

COPY project /app/project
COPY security /app/security/

FROM python:3.13-slim-bookworm@sha256:386df64585134ba00b1d5e307acb1e72f33e9e87dbbb00aad9b8f24dbb51db72

WORKDIR /app

# Copy the data generation script
COPY generate_linguistic_data.sh /app/generate_linguistic_data.sh
RUN chmod +x /app/generate_linguistic_data.sh
RUN /app/generate_linguistic_data.sh

WORKDIR /app

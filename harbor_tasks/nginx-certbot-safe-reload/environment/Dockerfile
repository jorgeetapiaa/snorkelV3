# Hint from Snorkel
# Base Dockerfile or image that fully sets up the environment, including all required tools, resources, and dependencies.
# It should be reproducible, lightweight, and run without privileged mode.

FROM python:3.13-slim-bookworm

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      nginx \
      certbot \
      ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Create basic nginx config
RUN echo 'events {}' > /etc/nginx/nginx.conf && \
    echo 'http { include /etc/nginx/conf.d/*.conf; }' >> /etc/nginx/nginx.conf

# Create empty vhost config directory
RUN mkdir -p /etc/nginx/conf.d

# Nginx default config lives under /etc/nginx
# Tests / agent will work from /app
WORKDIR /app

# Create postmortem directory
RUN mkdir -p /app
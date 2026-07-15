################################################################
#  _________     ______   _______  _        _______            #
#  \__   __/    (  ___ \ (  ____ \( (    /|(  ____ \|\     /|  #
#     ) (       | (   ) )| (    \/|  \  ( || (    \/| )   ( |  #
#     | | _____ | (__/ / | (__    |   \ | || |      | (___) |  #
#     | |(_____)|  __ (  |  __)   | (\ \) || |      |  ___  |  #
#     | |       | (  \ \ | (      | | \   || |      | (   ) |  #
#     | |       | )___) )| (____/\| )  \  || (____/\| )   ( |  #
#     )_(       |/ \___/ (_______/|/    )_)(_______/|/     \|  #
#                                                              #
################################################################
# This is a template Dockerfile for a task. You can use it as a starting point to create
# a new task.
# FROM ghcr.io/laude-institute/t-bench/ubuntu-24-04:20250624
FROM python:3.13-slim-bookworm

WORKDIR /app
WORKDIR /app
# Install system dependencies
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
# Install uv
RUN curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
# Add uv to PATH
ENV PATH="/root/.local/bin:${PATH}"
COPY . /app/
# Initialize uv project and install pytest
RUN uv init && uv add pytest==8.4.1

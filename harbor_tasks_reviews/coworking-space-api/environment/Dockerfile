FROM node:20-bookworm-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
    curl python3 python3-pip make g++ >/dev/null 2>&1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY task_file/package.json .
RUN npm install --quiet 2>/dev/null
COPY task_file/ .
RUN mkdir -p /app/data
EXPOSE 3000
CMD ["node", "server.js"]

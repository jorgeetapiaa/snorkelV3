FROM node:24.14.1-slim

ENV NODE_ENV=production
WORKDIR /app

RUN mkdir -p /app/output /app/runtime /app/src

COPY package.json /app/package.json
COPY src /app/src

EXPOSE 8780

CMD ["sleep", "infinity"]

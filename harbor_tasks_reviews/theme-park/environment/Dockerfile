FROM node:24.14.1-slim@sha256:b506e7321f176aae77317f99d67a24b272c1f09f1d10f1761f2773447d8da26c

ENV NODE_ENV=production

WORKDIR /app

RUN mkdir -p /app/output /app/runtime /app/src

COPY package.json /app/package.json
COPY src /app/src

EXPOSE 8780
CMD ["sleep", "infinity"]

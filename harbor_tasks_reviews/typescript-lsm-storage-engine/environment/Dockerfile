FROM node:20-bookworm-slim@sha256:2cf067cfed83d5ea958367df9f966191a942351a2df77d6f0193e162b5febfc0

LABEL harbor.rev=2

WORKDIR /app

COPY task_file/package.json task_file/tsconfig.json ./

RUN npm install

COPY task_file/src ./src
COPY task_file/.eslintrc.json task_file/.gitignore ./

RUN npm run build

CMD ["sleep", "infinity"]

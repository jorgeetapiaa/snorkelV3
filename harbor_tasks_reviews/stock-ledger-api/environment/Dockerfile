FROM golang:1.22.12@sha256:1cf6c45ba39db9fd6db16922041d074a63c935556a05c5ccb62d181034df7f02

WORKDIR /app

COPY task_file/ .

RUN go mod tidy && go build -o server .

EXPOSE 8080

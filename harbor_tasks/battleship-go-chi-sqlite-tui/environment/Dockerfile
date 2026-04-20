FROM golang:1.23.2-bookworm@sha256:2341ddffd3eddb72e0aebab476222fbc24d4a507c4d490a51892ec861bdb71fc

WORKDIR /app

COPY starter/ /app/

ENV CGO_ENABLED=1
RUN cd /app && go mod download

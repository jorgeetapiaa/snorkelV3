#!/usr/bin/env bash
set -euo pipefail

mkdir -p /app/src/auth /app/src/users /app/src/http /app/src/db /app/bin /app/sql /app/data /app/logs

# Shared core
cp /solution/reference_app/src/db/Db.kt /app/src/db/Db.kt
cp /solution/reference_app/src/db/Migrations.kt /app/src/db/Migrations.kt
cp /solution/reference_app/src/http/JsonUtil.kt /app/src/http/JsonUtil.kt
cp /solution/reference_app/src/http/HttpError.kt /app/src/http/HttpError.kt
cp /solution/reference_app/src/http/Router.kt /app/src/http/Router.kt
cp /solution/reference_app/src/auth/Passwords.kt /app/src/auth/Passwords.kt
cp /solution/reference_app/src/auth/Tokens.kt /app/src/auth/Tokens.kt
cp /solution/reference_app/src/auth/Session.kt /app/src/auth/Session.kt
cp /solution/reference_app/src/auth/AuthHandler.kt /app/src/auth/AuthHandler.kt
cp /solution/reference_app/src/users/User.kt /app/src/users/User.kt
cp /solution/reference_app/src/users/UserStore.kt /app/src/users/UserStore.kt

# M1-only top-level entry points
cp /solution/reference_app/src/Main_m1.kt /app/src/Main.kt
cp /solution/reference_app/src/AdminCli_m1.kt /app/src/AdminCli.kt

cp /solution/reference_app/sql/schema.sql /app/sql/schema.sql
cp /solution/reference_app/bin/api-server /app/bin/api-server
cp /solution/reference_app/bin/api-admin /app/bin/api-admin
cp /solution/reference_app/build.sh /app/build.sh
chmod +x /app/bin/api-server /app/bin/api-admin /app/build.sh

/app/build.sh
echo "Milestone 1 complete"

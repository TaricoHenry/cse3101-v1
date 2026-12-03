#!/bin/sh
# Alternative for a Mac with MariaDB installed when Docker is unavailable.
# Data and logs stay inside this project; no existing database is changed.
set -eu
cd "$(dirname "$0")/.."
project_directory="$(pwd)"
# Avoid starting a second server against the same data files.
if [ -f .local/mariadb.pid ] && kill -0 "$(cat .local/mariadb.pid)" 2>/dev/null; then
    echo "The project's MariaDB service is already running."
    exit 0
fi
mkdir -p .local/mariadb
if [ ! -d .local/mariadb/mysql ]; then
    mariadb-install-db --datadir="$project_directory/.local/mariadb" --auth-root-authentication-method=normal --skip-test-db
fi
exec mariadbd --datadir="$project_directory/.local/mariadb" \
    --socket=/private/tmp/ug-events-cse3101.sock --port=3307 \
    --bind-address=127.0.0.1 --skip-name-resolve \
    --pid-file="$project_directory/.local/mariadb.pid" \
    --log-error="$project_directory/.local/mariadb.log"

#!/bin/sh
# This optional native Mac helper does not change an existing system database.
# Stop on failed commands or unexpectedly unset variables.
set -eu
# Move to the project root regardless of where this script was called from.
cd "$(dirname "$0")/.."
# Keep an absolute project path for MariaDB's data and log options.
project_directory="$(pwd)"
# Check the saved process ID so a second server does not open the same data files.
if [ -f .local/mariadb.pid ] && kill -0 "$(cat .local/mariadb.pid)" 2>/dev/null; then
    # Explain why no additional server needs to be started.
    echo "The project's MariaDB service is already running."
    # Finish normally because the desired database process already exists.
    exit 0
# Continue with setup only when no current project database process was found.
fi
# Create the ignored local folder if this computer does not have it yet.
mkdir -p .local/mariadb
# Initialize MariaDB's own system tables only for a new local data directory.
if [ ! -d .local/mariadb/mysql ]; then
    # Prepare only this project directory; configure_local_db.py sets its passwords afterward.
    mariadb-install-db --datadir="$project_directory/.local/mariadb" --auth-root-authentication-method=normal --skip-test-db
# Finish initialization before attempting to launch the database process.
fi
# Replace this shell with MariaDB using the project data directory.
# Use the private project socket and local port 3307 for connections.
# Bind to this computer only, skip hostname lookups, and save the PID/logs under .local.
exec mariadbd --datadir="$project_directory/.local/mariadb" \
    --socket=/private/tmp/ug-events-cse3101.sock --port=3307 \
    --bind-address=127.0.0.1 --skip-name-resolve \
    --pid-file="$project_directory/.local/mariadb.pid" \
    --log-error="$project_directory/.local/mariadb.log"

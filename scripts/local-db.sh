#!/bin/sh
### Tarico Henry
### OPTIONAL NATIVE MAC MARIADB STARTUP SCRIP , SEPERATE FROM DOCKER COMPOSE
## DATABASE FILES GO UNDER THIS PROJECT'S .local FOLDER AND USE OUR PRIVATE SOCKET
## THIS DOESNT INITIALIZE AN UNRELATED SYSTEM DB , IT USES THE PROJECT DATA DIRECTORY
## FOLLOW THE CHECK THEN INITIALIZE THEN START FLOW WHEN EXPLAINING THIS TO THE GROUP

# Stop if a required command fails or we accidentally reference an unset variable.
# The native MariaDB commands must already be installed on this machine for this route.
set -eu
# Resolve the project root from this script's location before using any relative paths.
# This keeps .local attached to our checkout instead of whichever folder the terminal was in.
cd "$(dirname "$0")/.."
# Remember the absolute path once; MariaDB needs it for the data directory and log files.
# Quotes around later uses keep the whole path together if a folder name contains spaces.
project_directory="$(pwd)"
# If our PID file exists, read its saved process number and ask kill -0 if it still responds.
# kill -0 checks for a process without sending a termination signal. This is our simple
# already-running guard; it relies on that saved PID rather than inspecting the process name.
if [ -f .local/mariadb.pid ] && kill -0 "$(cat .local/mariadb.pid)" 2>/dev/null; then
    # Give a useful status message instead of trying to launch a second server on these files.
    echo "The project's MariaDB service is already running."
    # Exit successfully because this guard treats the recorded process as already started.
    exit 0
# If the guard didnt match, continue with the local directory checks and startup below.
fi
# -p makes the ignored data folder and its parents if missing; an existing folder is kept.
# Database files belong here rather than beside our tracked migrations and Python source.
mkdir -p .local/mariadb
# The mysql subfolder holds MariaDB's own system tables. Its absence tells this scrip
# to initialize a new directory; an existing directory is reused instead of being reset.
if [ ! -d .local/mariadb/mysql ]; then
    # Prepare MariaDB's internal tables in this project's folder and skip its sample test db.
    # normal selects password-style root authentication for this new local installation.
    # configure_local_db.py is the seperate step that sets passwords and the app account;
    # this startup scrip doesnt run that setup helper or create Django's model tables itself.
    mariadb-install-db --datadir="$project_directory/.local/mariadb" --auth-root-authentication-method=normal --skip-test-db
# Only launch the server after any needed initialization command has finished successfully.
fi
# exec replaces the shell with the native MariaDB server using the data files checked above.
# The socket is the specific local endpoint used by our configure/stop Python helpers.
# Port 3307 is for laptop TCP connections, and 127.0.0.1 keeps those connections local.
# --skip-name-resolve avoids DNS host lookups; PID and error log files stay in .local.
# The backslashes join this one command across readable lines; dont put comments after them.
# This port can conflict with the Docker db mapping if both routes are started together.
exec mariadbd --datadir="$project_directory/.local/mariadb" \
    --socket=/private/tmp/ug-events-cse3101.sock --port=3307 \
    --bind-address=127.0.0.1 --skip-name-resolve \
    --pid-file="$project_directory/.local/mariadb.pid" \
    --log-error="$project_directory/.local/mariadb.log"

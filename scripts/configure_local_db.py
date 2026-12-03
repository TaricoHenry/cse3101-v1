"""One-time setup for the optional native Mac MariaDB installation."""
from pathlib import Path

import MySQLdb
from dotenv import dotenv_values

# This script only targets the socket of the database started by local-db.sh.
project_directory = Path(__file__).resolve().parent.parent
settings = dotenv_values(project_directory / ".env")
socket_path = "/private/tmp/ug-events-cse3101.sock"

try:
    connection = MySQLdb.connect(unix_socket=socket_path, user="root", passwd=settings.get("DB_ROOT_PASSWORD", ""))
except MySQLdb.OperationalError:
    # A newly initialized local data directory does not have its root password yet.
    connection = MySQLdb.connect(unix_socket=socket_path, user="root")

with connection.cursor() as cursor:
    # The database name is fixed here so no SQL identifier comes from form input.
    cursor.execute("CREATE DATABASE IF NOT EXISTS ug_events CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    for host in ["localhost", "127.0.0.1"]:
        cursor.execute("CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s", ("ug_events", host, settings["DB_PASSWORD"]))
        cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", ("ug_events", host, settings["DB_PASSWORD"]))
        cursor.execute("GRANT ALL PRIVILEGES ON ug_events.* TO %s@%s", ("ug_events", host))
    # Remove anonymous users from this isolated installation.
    cursor.execute("SELECT User, Host FROM mysql.user WHERE User = ''")
    for user, host in cursor.fetchall():
        cursor.execute("DROP USER IF EXISTS %s@%s", (user, host))
    # Restrict root access to the local socket host and protect it with a password.
    cursor.execute("SELECT Host FROM mysql.user WHERE User = 'root'")
    for (host,) in cursor.fetchall():
        if host != "localhost":
            cursor.execute("DROP USER IF EXISTS %s@%s", ("root", host))
    cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", ("root", "localhost", settings["DB_ROOT_PASSWORD"]))
connection.close()
print("The isolated local MariaDB database is configured. No passwords were printed.")

"""One-time setup for the optional native Mac MariaDB installation."""
# Build file paths independently of the current terminal directory.
from pathlib import Path

# Connect directly to the isolated native MariaDB service for setup or shutdown.
import MySQLdb
# Read local settings from .env without hard-coding passwords in the source.
from dotenv import dotenv_values

# This script only targets the socket of the database started by local-db.sh.
project_directory = Path(__file__).resolve().parent.parent
# Read the local environment settings needed for this setup script.
settings = dotenv_values(project_directory / ".env")
# Select only this project's native MariaDB socket.
socket_path = "/private/tmp/ug-events-cse3101.sock"

# Handle the expected failure below so an invalid request gets a useful response.
try:
    # Open a direct connection to this isolated native MariaDB service.
    connection = MySQLdb.connect(unix_socket=socket_path, user="root", passwd=settings.get("DB_ROOT_PASSWORD", ""))
# Handle this expected exception and show the useful fallback instead of continuing the failed operation.
except MySQLdb.OperationalError:
    # A newly initialized local data directory does not have its root password yet.
    connection = MySQLdb.connect(unix_socket=socket_path, user="root")

# Open a database cursor and close it automatically when this block finishes.
with connection.cursor() as cursor:
    # The database name is fixed here so no SQL identifier comes from form input.
    cursor.execute("CREATE DATABASE IF NOT EXISTS ug_events CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    # Handle only the identified local database account hosts in this setup loop.
    for host in ["localhost", "127.0.0.1"]:
        # Create the project database or account only if it does not already exist.
        cursor.execute("CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s", ("ug_events", host, settings["DB_PASSWORD"]))
        # Set the password for this isolated local database account.
        cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", ("ug_events", host, settings["DB_PASSWORD"]))
        # Give the application account access only to this project database.
        cursor.execute("GRANT ALL PRIVILEGES ON ug_events.* TO %s@%s", ("ug_events", host))
    # Remove anonymous users from this isolated installation.
    cursor.execute("SELECT User, Host FROM mysql.user WHERE User = ''")
    # Handle only the identified local database account hosts in this setup loop.
    for user, host in cursor.fetchall():
        # Remove the identified unused/remote database account from this isolated installation.
        cursor.execute("DROP USER IF EXISTS %s@%s", (user, host))
    # Restrict root access to the local socket host and protect it with a password.
    cursor.execute("SELECT Host FROM mysql.user WHERE User = 'root'")
    # Handle only the identified local database account hosts in this setup loop.
    for (host,) in cursor.fetchall():
        # Remove extra root-account hosts from this isolated local database installation.
        if host != "localhost":
            # Remove the identified unused/remote database account from this isolated installation.
            cursor.execute("DROP USER IF EXISTS %s@%s", ("root", host))
    # Set the password for this isolated local database account.
    cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", ("root", "localhost", settings["DB_ROOT_PASSWORD"]))
# Close the direct MariaDB connection when the setup operation is finished.
connection.close()
# Print a short local setup/status message without displaying passwords.
print("The isolated local MariaDB database is configured. No passwords were printed.")

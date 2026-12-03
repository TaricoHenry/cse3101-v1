"""Stop only the native MariaDB service created for this project."""
# Build file paths independently of the current terminal directory.
from pathlib import Path
# Connect directly to the isolated native MariaDB service for setup or shutdown.
import MySQLdb
# Read local settings from .env without hard-coding passwords in the source.
from dotenv import dotenv_values

# Read the locally configured password without putting it in command-line arguments.
project_directory = Path(__file__).resolve().parent.parent
# Read the local environment settings needed for this setup script.
settings = dotenv_values(project_directory / ".env")
# Open a direct connection to this isolated native MariaDB service.
connection = MySQLdb.connect(
    # Target only the socket used by this project's native MariaDB service.
    unix_socket="/private/tmp/ug-events-cse3101.sock",
    # Use the local administrator account for shutdown and read its password from .env.
    user="root", passwd=settings["DB_ROOT_PASSWORD"],
)

# SQL SHUTDOWN closes the database cleanly and flushes its persistent files.
connection.cursor().execute("SHUTDOWN")
# Close the direct MariaDB connection when the setup operation is finished.
connection.close()
# Print a short local setup/status message without displaying passwords.
print("The project's native MariaDB service is stopping.")

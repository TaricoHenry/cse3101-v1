"""Stop only the native MariaDB service created for this project."""
from pathlib import Path
import MySQLdb
from dotenv import dotenv_values

# Read the ignored password without putting it in command-line arguments.
project_directory = Path(__file__).resolve().parent.parent
settings = dotenv_values(project_directory / ".env")
connection = MySQLdb.connect(
    unix_socket="/private/tmp/ug-events-cse3101.sock",
    user="root", passwd=settings["DB_ROOT_PASSWORD"],
)

# SQL SHUTDOWN closes the database cleanly and flushes its persistent files.
connection.cursor().execute("SHUTDOWN")
connection.close()
print("The project's native MariaDB service is stopping.")

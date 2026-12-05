### Tarico Henry
### CLEAN SHUTDOWN HELPER FOR OUR OPTIONAL NATIVE MARIADB SERVER
## USES THE SAME PROJECT SOCKET AS local-db.sh AND THE ROOT PASSWORD IN .env
## THIS DOESNT STOP THE DOCKER COMPOSE DB , THAT HAS ITS OWN CONTAINER LIFECYCLE
## THE AIM IS TO STOP CLEANLY AND KEEP THE SAVED DATABASE FILES FOR NEXT TIME

"""Stop only the native MariaDB service created for this project."""
# Build paths from this script's location so .env is found even when we run it
# from a different terminal directory. Path handles the folder joining for us.
from pathlib import Path
# Use our existing MariaDB-compatible Python driver to issue the shutdown command.
# This talks directly to the native database server instead of going through Django views.
import MySQLdb
# Read the root password from the local env file, not from source code or a shell argument.
# That keeps the actual password out of this tracked helper and its normal status output.
from dotenv import dotenv_values

# Resolve the parent project folder above scripts before looking up its .env file.
project_directory = Path(__file__).resolve().parent.parent
# Keep the settings in memory; the [] lookup below expects DB_ROOT_PASSWORD to be present.
# If the server is stopped or the password is wrong, this helper raises an error instead
# of pretending it has successfully shut down a database that it couldnt connect to.
settings = dotenv_values(project_directory / ".env")
# Open the administrator connection needed for SQL SHUTDOWN.
# We name the private socket explicitly so this targets the native server for this project.
connection = MySQLdb.connect(
    # Match local-db.sh and configure_local_db.py. This is a Unix socket path, not a web URL
    # or the 3307 Docker port mapping, so it uses the native setup's local connection route.
    unix_socket="/private/tmp/ug-events-cse3101.sock",
    # root has permission to stop the server. Read the configured value directly from
    # our dictionary; dont add a password print here when debugging the connection.
    user="root", passwd=settings["DB_ROOT_PASSWORD"],
)

# Send MariaDB its normal SHUTDOWN statement so it can stop and flush its own files cleanly.
# This stops the server process but doesnt delete the .local/mariadb data directory.
# Using the server command also avoids force-killing a process while it is writing data.
connection.cursor().execute("SHUTDOWN")
# Release our Python connection after requesting shutdown; there is no restart step here.
connection.close()
# Report that shutdown was requested without exposing the password or the env contents.
print("The project's native MariaDB service is stopping.")

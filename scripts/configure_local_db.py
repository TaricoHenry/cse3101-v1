### Tarico Henry
### ONE TIME CONFIG SCRIP FOR THE OPTIONAL NATIVE MAC MARIADB SETUP
## RUN THIS AGAINST THE PROJECT DB STARTED BY local-db.sh , NOT THE DOCKER DB
## IT CREATES THE APP DATABASE / ACCOUNT AND SETS THE LOCAL ROOT PASSWORD
## THIS DOES CHANGE DB ACCOUNTS SO READ THE FLOW BEFORE RUNNING IT AGAIN
## LONGER COMMNETS HERE SO EVERONE CAN EXPLAIN THE SETUP END 2 END

"""One-time setup for the optional native Mac MariaDB installation."""
# Path lets us build the project location from this file's actual path.
# We use it below so reading .env doesnt depend on the terminal's current directory.
from pathlib import Path

# MySQLdb is the installed mysqlclient driver, which can also connect to MariaDB.
# This helper talks directly to the server because Django's application account may
# not exist yet; it isnt using the ORM to create these database-level users or grants.
import MySQLdb
# dotenv_values reads our environment file into a dictionary for this script.
# The actual passwords stay in that local file and are never included in the status print.
from dotenv import dotenv_values

# Start with this file's resolved location, go up from scripts to the project root,
# and keep that path for finding .env even if the user launched us from another folder.
project_directory = Path(__file__).resolve().parent.parent
# Load the local database credentials without copying the values into our source code.
# Later [] lookups require those settings to exist; .get below has a fallback for initial root login.
settings = dotenv_values(project_directory / ".env")
# Use the private Unix socket selected in local-db.sh, not Docker's mapped TCP port.
# This is what points the helper at the project-owned native database installation.
socket_path = "/private/tmp/ug-events-cse3101.sock"

# First try the saved root password, which is needed when this local database has
# already been configured. The fallback below is for the first setup of a fresh directory.
try:
    # Connect as the local administrator through that exact socket so we can create
    # the app database and accounts. An absent root setting is tried as an empty password.
    connection = MySQLdb.connect(unix_socket=socket_path, user="root", passwd=settings.get("DB_ROOT_PASSWORD", ""))
# OperationalError can also mean a stopped server or incorrect credentials; this block
# only tries the initial password-free root login. It doesnt reset or bypass an existing password.
except MySQLdb.OperationalError:
    # A fresh native directory initialized with normal root authentication hasnt had
    # our chosen root password set yet. If this login also fails, let the error stop the scrip.
    connection = MySQLdb.connect(unix_socket=socket_path, user="root")

# The cursor sends SQL statements over the connection and reads their results.
# with closes the cursor after this block; the connection itself is closed separately below.
# Account-management statements here arent one Django transaction and may commit individually.
with connection.cursor() as cursor:
    # Create the native ug_events database if missing, using utf8mb4 for Unicode text.
    # This native helper uses the fixed database name below, even if DB_NAME was changed
    # in .env for Docker. It prepares the database; migrations still create Django's tables.
    cursor.execute("CREATE DATABASE IF NOT EXISTS ug_events CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    # MariaDB identifies an account by both user AND host. Prepare the fixed ug_events
    # account for these two local hosts so the native app can use its expected connection route.
    for host in ["localhost", "127.0.0.1"]:
        # Make the app account if missing, binding values through the driver rather than
        # building SQL with string concatenation. DB_PASSWORD comes from this project's env.
        cursor.execute("CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s", ("ug_events", host, settings["DB_PASSWORD"]))
        # Set its password even when the account already existed. This is why rerunning
        # the helper after changing DB_PASSWORD updates the native account's credentials.
        cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", ("ug_events", host, settings["DB_PASSWORD"]))
        # Grant the application account privileges on ug_events tables, not on every
        # database in the server. Django can then run migrations and use the ORM there.
        cursor.execute("GRANT ALL PRIVILEGES ON ug_events.* TO %s@%s", ("ug_events", host))
    # Ask this isolated server which anonymous accounts exist; a blank User is anonymous.
    # We read the actual host values first so the following loop removes those exact accounts.
    cursor.execute("SELECT User, Host FROM mysql.user WHERE User = ''")
    # fetchall returns the rows from that last query as (user, host) pairs.
    # This loops over database accounts, not over the portal's Django User records.
    for user, host in cursor.fetchall():
        # Remove the selected anonymous account from this project-owned native server.
        # IF EXISTS makes an already-removed account harmless when doing this setup again.
        cursor.execute("DROP USER IF EXISTS %s@%s", (user, host))
    # Find the root account's configured hosts before limiting it to localhost.
    # Our app uses ug_events; root is kept for local setup and the native shutdown helper.
    cursor.execute("SELECT Host FROM mysql.user WHERE User = 'root'")
    # Each result contains just one column, so (host,) unpacks that one-item row.
    for (host,) in cursor.fetchall():
        # Keep the localhost entry and remove the other root host entries from this
        # isolated installation. This is an account cleanup step , not a Django data cleanup.
        if host != "localhost":
            # Bind the selected host value rather than inserting it into the SQL text ourselves.
            cursor.execute("DROP USER IF EXISTS %s@%s", ("root", host))
    # Finally protect root@localhost with the required configured root password.
    # The stop helper reads this same value later to request a clean server shutdown.
    cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", ("root", "localhost", settings["DB_ROOT_PASSWORD"]))
# All account setup statements have finished, so release the connection explicitly.
# Creating the Django model tables is still the seperate manage.py migrate step.
connection.close()
# Confirm completion without printing settings, SQL parameters or any actual passwords.
print("The isolated local MariaDB database is configured. No passwords were printed.")

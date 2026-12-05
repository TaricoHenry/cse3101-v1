### Tarico Henry
### DOCKERFILE THAT BUILDS THE PYTHON IMAGE FOR OUR DJANGO PORTAL
## WE TRACK THIS SO EVERONE GETS THE SAME BUILD STEPS AND PROJECT DEPENDENCIES
## THIS IS THE WEB APP IMAGE , MARIADB RUNS AS A SEPERATE COMPOSE SERVICE
## READ TOP TO BOTTOM : BASE IMAGE , SYSTEM TOOLS , PYTHON PACKAGES , THEN OUR SOURCE
## LONGER COMMNETS SO THE GROUP CAN EXPLAIN THE BUILD AND STARTUP FLOW END 2 END

# Begin with a Python 3.12 slim image, which already gives us the Python interpreter.
# slim keeps the starting image relatively small; the build tools our db driver needs
# are installed below. This selects the 3.12 version family, not one fixed patch release.
FROM python:3.12-slim

# Set these environment values for the Python commands inside this image and container.
# PYTHONUNBUFFERED makes Python output appear straight away in the container logs,
# which helps us see startup errors without waiting for an output buffer to fill.
# PYTHONDONTWRITEBYTECODE stops normal imports writing .pyc cache files beside the source.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
# Use /app as the working folder for the following build steps and the default startup.
# Docker creates it if missing. Relative COPY destinations and our startup script path
# then resolve from here, so manage.py can be found at the expected project location.
WORKDIR /app

# These are operating-system packages , not packages installed into Python by pip.
# apt-get update refreshes the package lists before we ask apt-get to install anything.
# build-essential provides compiler tools and default-libmysqlclient-dev provides the
# database client headers/libraries needed when building our mysqlclient Python driver.
# pkg-config helps that build find the correct compiler and library settings.
# -y accepts the package prompt and --no-install-recommends leaves out optional extras.
# The && operators stop this sequence if an earlier command fails. Removing the downloaded
# apt lists in this same RUN instruction avoids saving those lists in the finished layer.
# Backslashes join the lines into one Docker instruction; dont add comments after them.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Copy the two dependency files into /app before copying the rest of the project.
# Docker can reuse the following pip-install layer when these files and its earlier
# inputs stay the same, even if we changed a view or template later in the build context.
# That saves us downloading and installing the same dependencies on every source change.
COPY requirements.txt requirements.lock.txt ./
# Install from the lock file so the group uses the recorded Python package versions.
# pip runs while BUILDING the image; it isnt downloading all the packages each time
# someone starts an existing container. --no-cache-dir leaves out pip's download cache,
# while Docker can still cache this build layer when its inputs have not changed.
RUN pip install --no-cache-dir -r requirements.lock.txt

# Now copy the rest of the allowed project files into the image's working folder.
# The first dot is the build context and the second dot is the current /app destination.
# .dockerignore controls which local files are left out of that context before COPY.
# This source-copy step comes after dependency installation so ordinary code edits
# dont force us to reinstall every Python package. Compose also mounts our checkout
# over /app during local development, letting the running container see current files.
COPY . .
# Document that the app expects port 8000 INSIDE the container, matching start.sh.
# EXPOSE is image metadata; it doesnt publish a port on the laptop by itself.
# Our compose.yaml ports setting makes the local browser connection available.
EXPOSE 8000
# This is the default command when the container STARTS , not another image-build step.
# The JSON array passes sh and the script path as seperate arguments. start.sh then
# applies migrations, optionally seeds demo records and execs Django's development server.
# Compose handles waiting for the database healthcheck before starting this web service;
# the Dockerfile builds our app environment but doesnt launch a database server inside it.
CMD ["sh", "scripts/start.sh"]

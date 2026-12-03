# Start with the same Python 3.12 version family used by this Django project.
FROM python:3.12-slim

# Print logs immediately and avoid generating cached bytecode in the image.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
# Run the remaining build/startup commands from the application directory.
WORKDIR /app

# Refresh package information, then install the compiler, MariaDB headers and pkg-config.
# These system packages let pip build the mysqlclient database connector.
# Remove the downloaded package lists afterward to keep the image smaller.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency lists first so Docker can reuse this layer when source comments change.
COPY requirements.txt requirements.lock.txt ./
# Install the exact dependency versions already verified for the project.
RUN pip install --no-cache-dir -r requirements.lock.txt

# Copy the application source, respecting the exclusions in .dockerignore.
COPY . .
# Document the internal Django port; Compose maps it to this computer's local port.
EXPOSE 8000
# Run migrations, optional demo seeding and the development server through the startup script.
CMD ["sh", "scripts/start.sh"]

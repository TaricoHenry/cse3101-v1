# Python 3.12 works with the selected Django 5.2 release family.
FROM python:3.12-slim

# Make logs appear immediately and avoid cached Python bytecode.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# mysqlclient needs these libraries to compile its MariaDB connector.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first so Docker can reuse this install layer.
COPY requirements.txt requirements.lock.txt ./
RUN pip install --no-cache-dir -r requirements.lock.txt

# Copy the application after installing its dependencies.
COPY . .
EXPOSE 8000
CMD ["sh", "scripts/start.sh"]

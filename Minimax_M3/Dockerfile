FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    REBLET_DB=/data/reblet.db

WORKDIR /app

# Install dependencies in their own layer for better caching.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application.
COPY app ./app

# Persistent volume for the SQLite database.
RUN mkdir -p /data
VOLUME ["/data"]

EXPOSE 8000

# Run uvicorn. The SQLite file lives in /data; we tell the app via REBLET_DB.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

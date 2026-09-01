FROM python:3.12-slim

WORKDIR /app

# System deps (reportlab needs some basic build tools on slim images)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# These get bind-mounted as volumes in production, but create them so
# the app doesn't crash on first boot if the mount isn't set up yet
RUN mkdir -p jobs generated

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "120", "dashboard:app"]

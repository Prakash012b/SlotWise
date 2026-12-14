# Use a lightweight Python image.
FROM python:3.14-slim

# Set the application working directory.
WORKDIR /app

# Prevent unnecessary Python cache files.
ENV PYTHONDONTWRITEBYTECODE=1

# Display application logs immediately.
ENV PYTHONUNBUFFERED=1

# Install Python dependencies.
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy the backend application into the container.
COPY . .

# Default application port.
ENV PORT=5000
EXPOSE 5000

# Start Gunicorn directly without using a shell.
# Listen on port 5000 for local and Railway deployment.
CMD ["gunicorn", "--bind", "[::]:5000", "--workers", "2", "--threads", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
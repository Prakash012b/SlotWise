# Use a lightweight Python image as the base environment.
FROM python:3.14-slim

# Set the working directory inside the Docker container.
WORKDIR /app

# Copy the Python dependency file into the container.
COPY requirements.txt .

# Install the packages required by SlotWise.
RUN pip install --no-cache-dir -r requirements.txt

# Copy the SlotWise project files into the container.
COPY . .

# Document the port used by the Flask application.
EXPOSE 5000

# Start the Flask application when the container runs.
CMD ["python", "app.py"]
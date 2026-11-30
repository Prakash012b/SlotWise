#docker compose up --build








from flask import Flask, jsonify

# Create the Flask application.
app = Flask(__name__)


# Homepage endpoint
@app.route("/")
def home():
    return jsonify({
        "application": "SlotWise",
        "message": "Appointment Booking and Scheduling API",
        "status": "running"
    })


# Health-check endpoint
@app.route("/health")
def health_check():
    return jsonify({
        "status": "healthy"
    })


# Run the application when this file is executed directly.
if __name__ == "__main__":
    # Listen on all network interfaces inside the Docker container.
    # allows the browser on Windows to access Flask through Docker.
    app.run(host="0.0.0.0", port=5000, debug=True)
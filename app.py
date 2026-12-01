#docker compose up --build








from flask import Flask, jsonify, render_template

# Create the Flask application.
app = Flask(__name__)


# Homepage route.
# Flask will load the HTML page from the templates folder.
@app.route("/")
def home():
    return render_template("index.html")


# Health-check route.
# This returns JSON so we can check whether the application is running.
@app.route("/health")
def health_check():
    return jsonify({
        "status": "healthy",
        "application": "SlotWise"
    })

# Browse services page.
@app.route("/services")
def services():

    # Sample services for the first version.
    service_list = [
        {
            "name": "Haircut",
            "category": "Barber",
            "duration": "30 minutes",
            "price": "€20"
        },
        {
            "name": "Beauty Treatment",
            "category": "Beauty",
            "duration": "60 minutes",
            "price": "€40"
        },
        {
            "name": "Tutoring Session",
            "category": "Education",
            "duration": "45 minutes",
            "price": "€25"
        }
    ]

    # Send the sample services to the HTML page.
    return render_template(
        "services.html",
        services=service_list
    )


# Run the application when this file is executed directly.
if __name__ == "__main__":
    # Listen on all network interfaces so Docker can expose the application.
    app.run(host="0.0.0.0", port=5000, debug=True)
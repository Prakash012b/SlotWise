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


# Run the application when this file is executed directly.
if __name__ == "__main__":
    # Listen on all network interfaces so Docker can expose the application.
    app.run(host="0.0.0.0", port=5000, debug=True)
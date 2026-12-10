#docker compose up --build






from flask import Flask, jsonify, render_template
from db import get_db_connection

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

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Retrieve services from the database.
    cursor.execute("""
        SELECT
            id,
            name,
            category,
            duration_minutes,
            price
        FROM services
        ORDER BY name
    """)

    service_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "services.html",
        services=service_list
    )



# Test the MySQL database connection.
@app.route("/database-test")
def database_test():

    try:
        connection = get_db_connection()

        # Create a cursor to run SQL commands.
        cursor = connection.cursor()

        # Check that MySQL responds.
        cursor.execute("SELECT 1")

        result = cursor.fetchone()

        cursor.close()
        connection.close()

        return {
            "database": "connected",
            "result": result[0]
        }

    except Exception as error:
        return {
            "database": "connection failed",
            "error": str(error)
        }, 500


# Run the application when this file is executed directly.
if __name__ == "__main__":
    # Listen on all network interfaces so Docker can expose the application.
    app.run(host="0.0.0.0", port=5000, debug=True)
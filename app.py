#docker compose up --build       to buid the project in docker



import os
import mysql.connector

from flask import (
    Flask,
    render_template,
    jsonify,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort
)

from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect
from db import get_db_connection

# Create the Flask application.
app = Flask(__name__)

# Configure the secret key used for Flask sessions.
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

# Protect POST requests against CSRF attacks.
csrf = CSRFProtect(app)

# Prevent JavaScript from reading the session cookie.
app.config["SESSION_COOKIE_HTTPONLY"] = True

# Reduce cross-site cookie usage.
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"



# Homepage route.
# Flask will load the HTML page from the templates folder.
@app.route("/")
def home():
# Redirect logged-in customers to their dashboard
    if session.get("role") == "customer":
        return redirect(url_for("customer_dashboard"))

    # Redirect logged-in providers to their dashboard
    if session.get("role") == "provider":
        return redirect(url_for("provider_dashboard"))

    # Display public homepage for guests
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

# Register a new customer or service provider.
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        # Retrieve information from the registration form.
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "")

        # Validate the registration information.
        if not full_name or not email or not password:
            flash("Please complete all fields.")
            return redirect(url_for("register"))

        if len(full_name) > 100 or len(email) > 150 or "@" not in email:
            flash("Please enter a valid name and email.")
            return redirect(url_for("register"))

        if len(password) < 8 or len(password) > 128:
            flash("Password must contain 8 to 128 characters.")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("register"))

        if role not in ["customer", "provider"]:
            flash("Please select a valid account type.")
            return redirect(url_for("register"))

        # Hash the password before saving it.
        password_hash = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            # Check whether the email is already registered.
            cursor.execute(
                "SELECT id FROM users WHERE email = %s",
                (email,)
            )

            if cursor.fetchone():
                flash("Email is already registered.")
                return redirect(url_for("register"))

            # Insert the new account into MySQL.
            cursor.execute("""
                INSERT INTO users
                (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
            """, (full_name, email, password_hash, role))

            connection.commit()

        except mysql.connector.IntegrityError:
            connection.rollback()
            flash("Unable to register this account.")
            return redirect(url_for("register"))

        finally:
            cursor.close()
            connection.close()

        flash("Registration successful. Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


# Authenticate an existing user.
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password or len(password) > 128:
            flash("Invalid email or password.")
            return redirect(url_for("login"))

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            # Find the registered user.
            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        # Verify the submitted password.
        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            flash("Invalid email or password.")
            return redirect(url_for("login"))

        if user["role"] not in ["customer", "provider"]:
            abort(403)

        # Clear any previous session.
        session.clear()

        # Remember the authenticated user.
        session["user_id"] = user["id"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]

        # Redirect according to the user's role.
        if user["role"] == "provider":
            return redirect(url_for("provider_dashboard"))

        return redirect(url_for("customer_dashboard"))

    return render_template("login.html")


@app.route("/provider/dashboard")
def provider_dashboard():

    # Check whether the user is logged in.
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Only service providers can access this dashboard.
    if session.get("role") != "provider":
        abort(403)

    return render_template("provider_dashboard.html")

@app.route("/customer/dashboard")
def customer_dashboard():

    # Check whether the user is logged in.
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Only customers can access this dashboard.
    if session.get("role") != "customer":
        abort(403)

    return render_template("customer_dashboard.html")


@app.route("/logout", methods=["POST"])
def logout():

    # Remove the authenticated user's session.
    session.clear()

    flash("You have been logged out.")

    return redirect(url_for("login"))


# Run the application when this file is executed directly.
if __name__ == "__main__":
    # Listen on all network interfaces so Docker can expose the application.
    app.run(host="0.0.0.0", port=5000, debug=True)
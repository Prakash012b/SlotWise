#docker compose up --build       to buid the project in docker



import os
import mysql.connector
import re
from decimal import Decimal, InvalidOperation
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect, generate_csrf, CSRFError
from db import get_db_connection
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
## importing the scheduling library
from scheduler import (
    calculate_end_time,
    generate_time_slots,
    validate_booking_time,
    has_overlap,
    OPENING_TIME,
    CLOSING_TIME
)
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo



# Create the Flask application.
app = Flask(__name__)

# Configure the secret key used for Flask sessions.
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

# Prevent JavaScript from reading the session cookie.
app.config["SESSION_COOKIE_HTTPONLY"] = True

# Reduce cross-site cookie usage.
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("COOKIE_SECURE", "false").lower() == "true"
)

# Protect POST requests against CSRF attacks.
csrf = CSRFProtect(app)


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



# Check whether the user is an authenticated provider.
def provider_access_error():

    if "user_id" not in session:
        return jsonify({
            "message": "Please log in."
        }), 401

    if session.get("role") != "provider":
        return jsonify({
            "message": "Provider access required."
        }), 403

    return None


# Validate service information before saving it.
def validate_service(data):

    if not isinstance(data, dict):
        return None

    name = data.get("name", "")
    category = data.get("category", "")
    description = data.get("description", "")

    if not all(isinstance(value, str) for value in
               [name, category, description]):
        return None

    name = name.strip()
    category = category.strip()
    description = description.strip()

    try:
        duration = int(str(data.get("duration_minutes")))
        price = Decimal(str(data.get("price")))

    except (ValueError, TypeError, InvalidOperation):
        return None

    if not price.is_finite():
        return None

    if (
        not name
        or not category
        or len(name) > 100
        or len(category) > 100
        or len(description) > 1000
        or duration < 15
        or duration > 480
        or price < 0
        or price > 999999.99
    ):
        return None

    return (
        name,
        category,
        duration,
        price.quantize(Decimal("0.01")),
        description
    )


@app.route("/api/health", methods=["GET"])
def api_health():

    return jsonify({
        "status": "ok",
        "application": "SlotWise"
    })

@app.route("/api/session", methods=["GET"])
def api_session():

    # Check whether the user is logged in.
    if "user_id" not in session:
        return jsonify({
            "authenticated": False
        })

    return jsonify({
        "authenticated": True,
        "user_id": session["user_id"],
        "full_name": session["full_name"],
        "role": session["role"]
    })


@app.route("/api/csrf", methods=["GET"])
def api_csrf():

    return jsonify({
        "csrf_token": generate_csrf()
    })

#
@app.route("/api/profile", methods=["GET"])
def api_profile():

    if "user_id" not in session:
        return jsonify({
            "message": "Please log in."
        }), 401

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, full_name, email, role
            FROM users
            WHERE id = %s
        """, (session["user_id"],))

        user = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    if not user:
        return jsonify({
            "message": "User not found."
        }), 404

    return jsonify(user)


# Allow authenticated users to update their own profiles.
@app.route("/api/profile", methods=["PUT"])
def api_update_profile():

    # Ensure the user is authenticated.
    if "user_id" not in session:

        return jsonify({
            "message": "Please log in."
        }), 401

    data = request.get_json(silent=True)

    # Ensure valid JSON information was submitted.
    if not isinstance(data, dict):

        return jsonify({
            "message": "Invalid profile information."
        }), 400

    # Only allow name and email updates.
    # Prevent changes to roles, IDs and passwords.
    if set(data.keys()) != {"full_name", "email"}:

        return jsonify({
            "message": "Only name and email can be updated."
        }), 400

    full_name = data.get("full_name")

    email = data.get("email")

    # Ensure both values are strings.
    if not isinstance(full_name, str) or not isinstance(email, str):

        return jsonify({
            "message": "Invalid profile information."
        }), 400

    # Remove unnecessary spaces.
    full_name = full_name.strip()

    email = email.strip().lower()

    # Validate the full name.
    if not full_name or len(full_name) > 100:

        return jsonify({
            "message": "Please enter a valid full name."
        }), 400

    # Perform basic email format validation.
    if (
        len(email) > 150 or
        not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
    ):

        return jsonify({
            "message": "Please enter a valid email address."
        }), 400

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        # Use the authenticated user's ID.
        user_id = session["user_id"]

        # Verify the account exists.
        cursor.execute("""
            SELECT id
            FROM users
            WHERE id = %s
        """, (user_id,))

        if cursor.fetchone() is None:

            return jsonify({
                "message": "User not found."
            }), 404

        # Check whether another account uses this email.
        cursor.execute("""
            SELECT id
            FROM users
            WHERE email = %s
            AND id != %s
        """, (
            email,
            user_id
        ))

        if cursor.fetchone():

            return jsonify({
                "message": "Email address is already in use."
            }), 409

        # Update only the authenticated user's profile.
        cursor.execute("""
            UPDATE users
            SET full_name = %s,
                email = %s
            WHERE id = %s
        """, (
            full_name,
            email,
            user_id
        ))

        connection.commit()

        # Update the name stored in the user's session.
        session["full_name"] = full_name

        return jsonify({
            "message": "Profile updated successfully."
        })

    except mysql.connector.IntegrityError as error:

        connection.rollback()

        # Handle duplicate emails, including simultaneous updates.
        if error.errno == 1062:

            return jsonify({
                "message": "Email address is already in use."
            }), 409

        app.logger.exception("Profile integrity error.")

        return jsonify({
            "message": "Unable to update profile."
        }), 500

    except mysql.connector.Error:

        connection.rollback()

        app.logger.exception("Profile update failed.")

        return jsonify({
            "message": "Unable to update profile."
        }), 500

    finally:

        # Close database resources.
        cursor.close()

        connection.close()

        

@app.errorhandler(CSRFError)
def handle_csrf_error(error):

    if request.path.startswith("/api/"):
        return jsonify({
            "message": "Invalid or missing security token."
        }), 400

    return "Invalid or missing security token.", 400


@app.route("/api/register", methods=["POST"])
def api_register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    # Read submitted registration information.
    full_name = data.get("full_name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    confirm_password = data.get("confirm_password", "")
    role = data.get("role", "")

    # Check that submitted values are strings.
    if not all(isinstance(value, str) for value in [
        full_name, email, password, confirm_password, role
    ]):
        return jsonify({
            "message": "Invalid registration information."
        }), 400

    full_name = full_name.strip()
    email = email.strip().lower()

    # Validate registration information.
    if not full_name or len(full_name) > 100:
        return jsonify({
            "message": "Enter a valid name."
        }), 400

    if "@" not in email or len(email) > 150:
        return jsonify({
            "message": "Enter a valid email address."
        }), 400

    if len(password) < 8 or len(password) > 128:
        return jsonify({
            "message": "Password must contain 8 to 128 characters."
        }), 400

    if password != confirm_password:
        return jsonify({
            "message": "Passwords do not match."
        }), 400

    if role not in ["customer", "provider"]:
        return jsonify({
            "message": "Invalid account type."
        }), 400

    # Hash the password before storing it.
    password_hash = generate_password_hash(password)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id FROM users WHERE email = %s
        """, (email,))

        if cursor.fetchone():
            return jsonify({
                "message": "Email is already registered."
            }), 409

        cursor.execute("""
            INSERT INTO users
            (full_name, email, password_hash, role)
            VALUES (%s, %s, %s, %s)
        """, (full_name, email, password_hash, role))

        connection.commit()

    except mysql.connector.IntegrityError:
        connection.rollback()

        return jsonify({
            "message": "Unable to register this account."
        }), 409

    finally:
        cursor.close()
        connection.close()

    return jsonify({
        "message": "Registration successful."
    }), 201


@app.route("/api/login", methods=["POST"])
def api_login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "message": "Invalid credentials."
        }), 400

    email = email.strip().lower()

    if not email or not password or len(password) > 128:
        return jsonify({
            "message": "Invalid email or password."
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT * FROM users
            WHERE email = %s
        """, (email,))

        user = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    # Verify the password.
    if not user or not check_password_hash(
        user["password_hash"], password
    ):
        return jsonify({
            "message": "Invalid email or password."
        }), 401

    if user["role"] not in ["customer", "provider"]:
        return jsonify({
            "message": "Invalid account role."
        }), 403

    # Create the authenticated session.
    session.clear()

    session["user_id"] = user["id"]
    session["full_name"] = user["full_name"]
    session["role"] = user["role"]

    return jsonify({
        "message": "Login successful.",
        "full_name": user["full_name"],
        "role": user["role"]
    })


@app.route("/api/logout", methods=["POST"])
def api_logout():

    session.clear()

    return jsonify({
        "message": "Logout successful."
    })

@app.route("/api/services", methods=["GET"])
def api_services():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, name, category,
                   duration_minutes, price, description
            FROM services
            ORDER BY name
        """)

        services = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return jsonify(services)

# Return services belonging to the logged-in provider.
@app.route("/api/provider/services", methods=["GET"])
def api_provider_services():

    error = provider_access_error()

    if error is not None:
        return error

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, name, category,
                   duration_minutes, price, description
            FROM services
            WHERE provider_id = %s
            ORDER BY name
        """, (session["user_id"],))

        services = cursor.fetchall()

        return jsonify(services)

    finally:
        cursor.close()
        connection.close()


# Create a service for the logged-in provider.
@app.route("/api/services", methods=["POST"])
def api_create_service():

    error = provider_access_error()

    if error is not None:
        return error

    service = validate_service(
        request.get_json(silent=True)
    )

    if service is None:
        return jsonify({
            "message": "Invalid service details."
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO services
            (provider_id, name, category,
             duration_minutes, price, description)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (session["user_id"], *service))

        service_id = cursor.lastrowid

        connection.commit()

        return jsonify({
            "message": "Service created successfully.",
            "id": service_id
        }), 201

    finally:
        cursor.close()
        connection.close()

# Update a service owned by the logged-in provider.
@app.route("/api/services/<int:service_id>", methods=["PUT"])
def api_update_service(service_id):

    error = provider_access_error()

    if error is not None:
        return error

    service = validate_service(
        request.get_json(silent=True)
    )

    if service is None:
        return jsonify({
            "message": "Invalid service details."
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # Check service ownership.
        cursor.execute("""
            SELECT id FROM services
            WHERE id = %s AND provider_id = %s
            FOR UPDATE
        """, (service_id, session["user_id"]))

        if cursor.fetchone() is None:
            return jsonify({
                "message": "Service not found."
            }), 404

        cursor.execute("""
            UPDATE services
            SET name = %s,
                category = %s,
                duration_minutes = %s,
                price = %s,
                description = %s
            WHERE id = %s AND provider_id = %s
        """, (*service, service_id, session["user_id"]))

        connection.commit()

        return jsonify({
            "message": "Service updated successfully."
        })

    finally:
        cursor.close()
        connection.close()


# Delete a service owned by the logged-in provider.
@app.route("/api/services/<int:service_id>", methods=["DELETE"])
def api_delete_service(service_id):

    error = provider_access_error()

    if error is not None:
        return error

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM services
            WHERE id = %s AND provider_id = %s
        """, (service_id, session["user_id"]))

        if cursor.rowcount == 0:
            return jsonify({
                "message": "Service not found."
            }), 404

        connection.commit()

        return jsonify({
            "message": "Service deleted successfully."
        })

    except mysql.connector.IntegrityError:

        connection.rollback()

        return jsonify({
            "message": "This service cannot be deleted "
                       "because it has related records."
        }), 409

    finally:
        cursor.close()
        connection.close()


## booking helper functions : Starts

# Use Irish local time for appointment scheduling.
def current_local_time():

    return datetime.now(ZoneInfo("Europe/Dublin"))


# Check whether the logged-in user is a customer.
def customer_access_error():

    if "user_id" not in session:
        return jsonify({
            "message": "Please log in."
        }), 401

    if session.get("role") != "customer":
        return jsonify({
            "message": "Customer access required."
        }), 403

    return None


# Convert a submitted date into a Python date object.
def parse_appointment_date(value):

    try:

        selected_date = date.fromisoformat(value)

    except (ValueError, TypeError):
        return None

    today = current_local_time().date()

    # Allow appointments up to 90 days in advance.
    if selected_date < today:
        return None

    if selected_date > today + timedelta(days=90):
        return None

    return selected_date


# MySQL may return TIME values as timedelta objects.
# Convert them into Python time objects for the scheduler.
def convert_mysql_time(value):

    if isinstance(value, timedelta):

        return (
            datetime.combine(date.today(), time.min)
            + value
        ).time()

    return value


# Retrieve active appointments belonging to a provider.
def get_provider_bookings(
    cursor,
    provider_id,
    appointment_date,
    lock=False,
    exclude_appointment_id=None
):

    query = """
        SELECT a.start_time, a.end_time
        FROM appointments a
        JOIN services s
            ON a.service_id = s.id
        WHERE s.provider_id = %s
        AND a.appointment_date = %s
        AND a.status = 'booked'
    """

    parameters = [provider_id, appointment_date]

    # Ignore the appointment being rescheduled.
    if exclude_appointment_id is not None:

        query += " AND a.id != %s"

        parameters.append(exclude_appointment_id)

    # Lock matching records when performing an update.
    if lock:

        query += " FOR UPDATE"

    cursor.execute(query, tuple(parameters))

    # Convert MySQL time values into Python time objects.
    return [
        (
            convert_mysql_time(record["start_time"]),
            convert_mysql_time(record["end_time"])
        )
        for record in cursor.fetchall()
    ]


# Remove time slots that have already passed today.
def remove_past_slots(slots, appointment_date):

    now = current_local_time()

    if appointment_date != now.date():
        return slots

    return [
        slot for slot in slots
        if time.fromisoformat(slot) > now.time()
    ]

##Booking helper functions ends##

# Retrieve the working hours configured by a provider.
def get_provider_hours(cursor, provider_id, lock=False):

    query = """
        SELECT opening_time, closing_time
        FROM users
        WHERE id = %s
        AND role = 'provider'
    """

    # Use a locking read during booking transactions.
    if lock:

        query += " FOR UPDATE"

    cursor.execute(query, (provider_id,))

    provider = cursor.fetchone()

    if provider is None:

        raise ValueError("Provider not found.")

    # Convert MySQL TIME values into Python time objects.
    opening_time = convert_mysql_time(
        provider["opening_time"]
    )

    closing_time = convert_mysql_time(
        provider["closing_time"]
    )

    return opening_time, closing_time



# Retrieve information about one selected service.
@app.route("/api/services/<int:service_id>", methods=["GET"])
def api_service_details(service_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Join the users table to retrieve the provider's name.
        cursor.execute("""
            SELECT s.id,
                   s.name,
                   s.category,
                   s.duration_minutes,
                   s.price,
                   s.description,
                   u.full_name AS provider_name
            FROM services s
            JOIN users u ON s.provider_id = u.id
            WHERE s.id = %s
        """, (service_id,))

        service = cursor.fetchone()

        if service is None:
            return jsonify({
                "message": "Service not found."
            }), 404

        return jsonify(service)

    finally:

        cursor.close()
        connection.close()


# Retrieve available appointment slots for a selected service.
@app.route(
    "/api/services/<int:service_id>/availability",
    methods=["GET"]
)
def api_service_availability(service_id):

    # Retrieve and validate the selected appointment date.
    appointment_date = parse_appointment_date(
        request.args.get("date")
    )

    if appointment_date is None:

        return jsonify({
            "message": "Invalid appointment date."
        }), 400

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        # Retrieve the selected service and its provider.
        cursor.execute("""
            SELECT id, provider_id, duration_minutes
            FROM services
            WHERE id = %s
        """, (service_id,))

        service = cursor.fetchone()

        # Ensure the requested service exists.
        if service is None:

            return jsonify({
                "message": "Service not found."
            }), 404

        # Retrieve the provider's configured working hours.
        opening_time, closing_time = get_provider_hours(
            cursor,
            service["provider_id"]
        )

        # Retrieve existing bookings to prevent overlapping
        # appointments for the same provider.
        existing_bookings = get_provider_bookings(
            cursor,
            service["provider_id"],
            appointment_date
        )

        # Generate available slots using the custom
        # scheduling library and provider working hours.
        available_slots = generate_time_slots(
            opening_time,
            closing_time,
            service["duration_minutes"],
            existing_bookings
        )

        # Remove time slots that have already passed.
        available_slots = remove_past_slots(
            available_slots,
            appointment_date
        )

        # Return available appointment slots to the frontend.
        return jsonify({
            "service_id": service_id,
            "date": appointment_date.isoformat(),
            "available_slots": available_slots
        })

    except mysql.connector.Error:

        app.logger.exception(
            "Unable to retrieve appointment availability."
        )

        return jsonify({
            "message": "Unable to retrieve available time slots."
        }), 500

    finally:

        # Close database resources.
        cursor.close()

        connection.close()


# Create an appointment for an authenticated customer.
@app.route("/api/appointments", methods=["POST"])
def api_create_appointment():

    error = customer_access_error()

    if error is not None:
        return error

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid booking information."
        }), 400

    # Validate the selected appointment date.
    appointment_date = parse_appointment_date(
        data.get("appointment_date")
    )

    if appointment_date is None:
        return jsonify({
            "message": "Invalid appointment date."
        }), 400

    # Validate the service ID and selected time.
    try:

        service_id = int(str(data.get("service_id")))

        start_time = datetime.strptime(
            data.get("start_time"),
            "%H:%M"
        ).time()

        if service_id <= 0:
            raise ValueError()

    except (ValueError, TypeError):

        return jsonify({
            "message": "Invalid booking information."
        }), 400

    # Reject times that have already passed today.
    now = current_local_time()

    if (
        appointment_date == now.date()
        and start_time <= now.time()
    ):
        return jsonify({
            "message": "Appointment time has already passed."
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Start a transaction to protect booking consistency.
        connection.start_transaction()

        cursor.execute("""
            SELECT provider_id
            FROM services
            WHERE id = %s
        """, (service_id,))

        service = cursor.fetchone()

        if service is None:
            return jsonify({
                "message": "Service not found."
            }), 404

        provider_id = service["provider_id"]

        # Lock the provider record.
        # Concurrent bookings for the same provider must wait.
        cursor.execute("""
            SELECT id
            FROM users
            WHERE id = %s
            FOR UPDATE
        """, (provider_id,))

        cursor.fetchone()

        # Recheck the service after obtaining the lock.
        cursor.execute("""
            SELECT provider_id, duration_minutes
            FROM services
            WHERE id = %s AND provider_id = %s
            FOR UPDATE
        """, (service_id, provider_id))

        service = cursor.fetchone()

        if service is None:
            return jsonify({
                "message": "Service not found."
            }), 404

        duration = service["duration_minutes"]

       # Retrieve the provider's current working hours.
        opening_time, closing_time = get_provider_hours(
          cursor,
          provider_id,
          lock=True
        )  

        # Validate the booking against the provider's working hours.
        if not validate_booking_time(
            start_time,
            duration,
            opening_time,
            closing_time
        ):

            return jsonify({
                "message": "Appointment is outside working hours."
            }), 400

       # Retrieve existing appointments for the provider.
        # Lock the records during the booking transaction.
        existing_bookings = get_provider_bookings(
            cursor,
            provider_id,
            appointment_date,
            lock=True
        )

        # Calculate when the requested appointment will finish.
        end_time = calculate_end_time(
            start_time,
            duration
        )

        # Check whether the requested appointment overlaps
        # with an existing provider appointment.
        for booked_start, booked_end in existing_bookings:

            if has_overlap(
                start_time,
                end_time,
                booked_start,
                booked_end
            ):

                return jsonify({
                    "message": "This appointment time is already booked."
                }), 409

        # Generate available slots using provider working hours.
        available_slots = generate_time_slots(
            opening_time,
            closing_time,
            duration,
            existing_bookings
        )

        # Ensure the requested time is a valid appointment slot.
        if start_time.strftime("%H:%M") not in available_slots:

            return jsonify({
                "message": "Please select an available time slot."
            }), 400
        
        # Save the appointment using the authenticated customer ID.
        cursor.execute("""
            INSERT INTO appointments
            (
                customer_id,
                service_id,
                appointment_date,
                start_time,
                end_time,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            session["user_id"],
            service_id,
            appointment_date,
            start_time.strftime("%H:%M:%S"),
            end_time.strftime("%H:%M:%S"),
            "booked"
        ))

        appointment_id = cursor.lastrowid

        # Permanently save the successful transaction.
        connection.commit()

        return jsonify({
            "message": "Appointment booked successfully.",
            "appointment_id": appointment_id
        }), 201

    except mysql.connector.Error:

        connection.rollback()

        app.logger.exception("Appointment booking failed.")

        return jsonify({
            "message": "Unable to complete booking. Please try again."
        }), 500

    finally:

        # Release any remaining transaction locks.
        if connection.in_transaction:
            connection.rollback()

        cursor.close()
        connection.close()


# Retrieve appointments belonging to the logged-in user.
@app.route("/api/appointments", methods=["GET"])
def api_view_appointments():

    # Prevent unauthenticated access.
    if "user_id" not in session:

        return jsonify({
            "message": "Please log in."
        }), 401

    user_id = session["user_id"]

    role = session.get("role")

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        # Retrieve appointment, service and user information.
        query = """
            SELECT
                a.id,
                a.service_id,
                a.appointment_date,
                a.start_time,
                a.end_time,
                a.status,
                s.name AS service_name,
                s.price,
                c.full_name AS customer_name,
                p.full_name AS provider_name
            FROM appointments a
            JOIN services s
                ON a.service_id = s.id
            JOIN users c
                ON a.customer_id = c.id
            JOIN users p
                ON s.provider_id = p.id
        """

        # Customers can only view their own appointments.
        if role == "customer":

            query += " WHERE a.customer_id = %s"

        # Providers can only view appointments for their services.
        elif role == "provider":

            query += " WHERE s.provider_id = %s"

        else:

            return jsonify({
                "message": "Access denied."
            }), 403

        # Display appointments in date and time order.
        query += """
            ORDER BY a.appointment_date DESC,
                     a.start_time DESC
        """

        cursor.execute(query, (user_id,))

        appointments = cursor.fetchall()

        # Convert MySQL date and time values into JSON strings.
        for appointment in appointments:

            appointment["appointment_date"] = (
                appointment["appointment_date"].isoformat()
            )

            appointment["start_time"] = (
                convert_mysql_time(
                    appointment["start_time"]
                ).strftime("%H:%M")
            )

            appointment["end_time"] = (
                convert_mysql_time(
                    appointment["end_time"]
                ).strftime("%H:%M")
            )

        return jsonify(appointments)

    finally:

        cursor.close()
        connection.close()


# Cancel an existing appointment.
@app.route(
    "/api/appointments/<int:appointment_id>/cancel",
    methods=["PATCH"]
)
def api_cancel_appointment(appointment_id):

    # Only authenticated users can cancel appointments.
    if "user_id" not in session:

        return jsonify({
            "message": "Please log in."
        }), 401

    user_id = session["user_id"]

    role = session.get("role")

    if role not in ["customer", "provider"]:

        return jsonify({
            "message": "Access denied."
        }), 403

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        # Begin a transaction before updating the appointment.
        connection.start_transaction()

        query = """
            SELECT
                a.id,
                a.status,
                a.appointment_date,
                a.start_time
            FROM appointments a
            JOIN services s
                ON a.service_id = s.id
            WHERE a.id = %s
        """

        # Check that the appointment belongs to this user.
        if role == "customer":

            query += " AND a.customer_id = %s"

        else:

            query += " AND s.provider_id = %s"

        # Lock the selected appointment during cancellation.
        query += " FOR UPDATE"

        cursor.execute(
            query,
            (appointment_id, user_id)
        )

        appointment = cursor.fetchone()

        # Do not expose appointments belonging to other users.
        if appointment is None:

            return jsonify({
                "message": "Appointment not found."
            }), 404

        # Prevent repeated cancellation.
        if appointment["status"] != "booked":

            return jsonify({
                "message": "Appointment is not active."
            }), 409

        now = current_local_time()

        appointment_start = datetime.combine(
            appointment["appointment_date"],
            convert_mysql_time(
                appointment["start_time"]
            )
        )

        # Prevent cancellation after the appointment has started.
        if appointment_start <= now.replace(tzinfo=None):

            return jsonify({
                "message": "Past appointments cannot be cancelled."
            }), 400

        # Update the status instead of deleting the record.
        cursor.execute("""
            UPDATE appointments
            SET status = 'cancelled'
            WHERE id = %s
        """, (appointment_id,))

        connection.commit()

        return jsonify({
            "message": "Appointment cancelled successfully."
        })

    except mysql.connector.Error:

        connection.rollback()

        app.logger.exception(
            "Appointment cancellation failed."
        )

        return jsonify({
            "message": "Unable to cancel appointment."
        }), 500

    finally:

        # Release transaction locks if an error occurred.
        if connection.in_transaction:
            connection.rollback()

        cursor.close()
        connection.close()


#reschedule
# Allow customers to change the date and time of a booking.
@app.route(
    "/api/appointments/<int:appointment_id>/reschedule",
    methods=["PATCH"]
)
def api_reschedule_appointment(appointment_id):

    # Only authenticated customers can reschedule.
    access_error = customer_access_error()

    if access_error:
        return access_error

    data = request.get_json(silent=True)

    # Validate the submitted JSON information.
    if not isinstance(data, dict):

        return jsonify({
            "message": "Invalid appointment information."
        }), 400

    # Validate the requested appointment date.
    appointment_date = parse_appointment_date(
        data.get("appointment_date")
    )

    if appointment_date is None:

        return jsonify({
            "message": "Invalid appointment date."
        }), 400

    # Convert the submitted time into a Python time object.
    try:

        start_time = datetime.strptime(
            data.get("start_time"),
            "%H:%M"
        ).time()

    except (ValueError, TypeError):

        return jsonify({
            "message": "Invalid appointment time."
        }), 400

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        connection.start_transaction()

        # Find the provider associated with this appointment.
        cursor.execute("""
            SELECT s.provider_id
            FROM appointments a
            JOIN services s
                ON a.service_id = s.id
            WHERE a.id = %s
            AND a.customer_id = %s
        """, (
            appointment_id,
            session["user_id"]
        ))

        record = cursor.fetchone()

        if record is None:

            return jsonify({
                "message": "Appointment not found."
            }), 404

        provider_id = record["provider_id"]

        # Lock the provider record using the same approach
        # as the original booking API.
        cursor.execute("""
            SELECT id FROM users
            WHERE id = %s
            FOR UPDATE
        """, (provider_id,))

        cursor.fetchone()

        # Retrieve and lock the appointment being updated.
        cursor.execute("""
            SELECT
                a.id,
                a.status,
                a.appointment_date,
                a.start_time,
                s.duration_minutes
            FROM appointments a
            JOIN services s
                ON a.service_id = s.id
            WHERE a.id = %s
            AND a.customer_id = %s
            AND s.provider_id = %s
            FOR UPDATE
        """, (
            appointment_id,
            session["user_id"],
            provider_id
        ))

        appointment = cursor.fetchone()

        if appointment is None:

            return jsonify({
                "message": "Appointment not found."
            }), 404

        # Cancelled appointments cannot be rescheduled.
        if appointment["status"] != "booked":

            return jsonify({
                "message": "Appointment is not active."
            }), 409

        now = current_local_time().replace(tzinfo=None)

        # Prevent changes to appointments that have started.
        original_start = datetime.combine(
            appointment["appointment_date"],
            convert_mysql_time(
                appointment["start_time"]
            )
        )

        if original_start <= now:

            return jsonify({
                "message": "Past appointments cannot be rescheduled."
            }), 400

        # Prevent rescheduling to a time in the past.
        new_start = datetime.combine(
            appointment_date,
            start_time
        )

        if new_start <= now:

            return jsonify({
                "message": "Please select a future appointment."
            }), 400

        duration = appointment["duration_minutes"]

        # Retrieve working hours before validating the new appointment.
        opening_time, closing_time = get_provider_hours(
            cursor,
            provider_id,
            lock=True
        )

        # Ensure the new appointment fits within working hours.
        if not validate_booking_time(
            start_time,
            duration,
            opening_time,
            closing_time
        ):

            return jsonify({
                "message": "Appointment is outside working hours."
            }), 400

        end_time = calculate_end_time(
            start_time,
            duration
        )

        # Retrieve existing provider appointments.
        # Exclude the appointment currently being rescheduled.
        existing_bookings = get_provider_bookings(
            cursor,
            provider_id,
            appointment_date,
            lock=True,
            exclude_appointment_id=appointment_id
        )

        # Calculate the new appointment end time.
        end_time = calculate_end_time(
            start_time,
            duration
        )

        # Check for conflicts with other appointments.
        for booked_start, booked_end in existing_bookings:

            if has_overlap(
                start_time,
                end_time,
                booked_start,
                booked_end
            ):

                return jsonify({
                    "message": "This appointment time is already booked."
                }), 409

        # Generate available slots using provider working hours.
        available_slots = generate_time_slots(
            opening_time,
            closing_time,
            duration,
            existing_bookings
        )

        # Validate the selected replacement time.
        if start_time.strftime("%H:%M") not in available_slots:

            return jsonify({
                "message": "Please select an available time slot."
            }), 400

        # Update the existing appointment rather than creating another.
        cursor.execute("""
            UPDATE appointments
            SET appointment_date = %s,
                start_time = %s,
                end_time = %s
            WHERE id = %s
        """, (
            appointment_date,
            start_time.strftime("%H:%M:%S"),
            end_time.strftime("%H:%M:%S"),
            appointment_id
        ))

        connection.commit()

        return jsonify({
            "message": "Appointment rescheduled successfully."
        })

    except mysql.connector.Error:

        connection.rollback()

        app.logger.exception(
            "Appointment rescheduling failed."
        )

        return jsonify({
            "message": "Unable to reschedule appointment."
        }), 500

    finally:

        # Release database locks and close the connection.
        if connection.in_transaction:
            connection.rollback()

        cursor.close()
        connection.close()


# Retrieve the logged-in provider's working hours.
@app.route("/api/provider/availability", methods=["GET"])
def api_provider_availability():

    # Restrict access to provider accounts.
    access_error = provider_access_error()

    if access_error:
        return access_error

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        opening_time, closing_time = get_provider_hours(
            cursor,
            session["user_id"]
        )

        return jsonify({

            "opening_time": opening_time.strftime("%H:%M"),

            "closing_time": closing_time.strftime("%H:%M")

        })

    except ValueError:

        return jsonify({
            "message": "Provider not found."
        }), 404

    finally:

        cursor.close()

        connection.close()


# Allow providers to update their daily working hours.
@app.route("/api/provider/availability", methods=["PUT"])
def api_update_provider_availability():

    access_error = provider_access_error()

    if access_error:
        return access_error

    data = request.get_json(silent=True)

    # Validate the submitted information.
    if not isinstance(data, dict):

        return jsonify({
            "message": "Invalid working hours."
        }), 400

    try:

        opening_time = datetime.strptime(
            data.get("opening_time"),
            "%H:%M"
        ).time()

        closing_time = datetime.strptime(
            data.get("closing_time"),
            "%H:%M"
        ).time()

    except (ValueError, TypeError):

        return jsonify({
            "message": "Invalid working hours."
        }), 400

    # Closing time must be after opening time.
    if opening_time >= closing_time:

        return jsonify({
            "message": "Closing time must be after opening time."
        }), 400

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        connection.start_transaction()

        provider_id = session["user_id"]

        # Lock the provider record to coordinate with booking
        # and rescheduling transactions.
        get_provider_hours(
            cursor,
            provider_id,
            lock=True
        )

        # Retrieve existing appointments for this provider.
        cursor.execute("""
            SELECT
                a.appointment_date,
                a.start_time,
                a.end_time
            FROM appointments a
            JOIN services s
                ON a.service_id = s.id
            WHERE s.provider_id = %s
            AND a.status = 'booked'
            AND a.appointment_date >= %s
            FOR UPDATE
        """, (
            provider_id,
            current_local_time().date()
        ))

        appointments = cursor.fetchall()

        now = current_local_time().replace(tzinfo=None)

        # Prevent working hour changes that would invalidate
        # existing future appointments.
        for appointment in appointments:

            booked_start = convert_mysql_time(
                appointment["start_time"]
            )

            booked_end = convert_mysql_time(
                appointment["end_time"]
            )

            appointment_end = datetime.combine(
                appointment["appointment_date"],
                booked_end
            )

            # Ignore appointments that have already finished.
            if appointment_end <= now:
                continue

            if (
                booked_start < opening_time or
                booked_end > closing_time
            ):

                return jsonify({
                    "message":
                        "New working hours conflict with existing appointments."
                }), 409

        # Update only the authenticated provider's record.
        cursor.execute("""
            UPDATE users
            SET opening_time = %s,
                closing_time = %s
            WHERE id = %s
            AND role = 'provider'
        """, (
            opening_time.strftime("%H:%M:%S"),
            closing_time.strftime("%H:%M:%S"),
            provider_id
        ))

        connection.commit()

        return jsonify({
            "message": "Working hours updated successfully."
        })

    except ValueError:

        return jsonify({
            "message": "Provider not found."
        }), 404

    except mysql.connector.Error:

        connection.rollback()

        app.logger.exception(
            "Working hours update failed."
        )

        return jsonify({
            "message": "Unable to update working hours."
        }), 500

    finally:

        # Release database locks and resources.
        if connection.in_transaction:
            connection.rollback()

        cursor.close()

        connection.close()



# Run the application when this file is executed directly.
if __name__ == "__main__":
    # Listen on all network interfaces so Docker can expose the application.
    app.run(host="0.0.0.0", port=5000, debug=True)
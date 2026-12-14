from app import app
from datetime import date, timedelta
from uuid import uuid4
from werkzeug.security import generate_password_hash
from db import get_db_connection


# Guests must not be allowed to create appointments.
def test_guest_booking():

    client = app.test_client()

    token = client.get("/api/csrf").get_json()["csrf_token"]

    response = client.post(
        "/api/appointments",
        json={},
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 401


# Providers must not use customer-only booking functionality.
def test_provider_booking():

    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "provider"

    token = client.get("/api/csrf").get_json()["csrf_token"]

    response = client.post(
        "/api/appointments",
        json={},
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 403


# Appointments cannot be booked for a past date.
def test_past_booking_date():

    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "customer"

    token = client.get("/api/csrf").get_json()["csrf_token"]

    yesterday = date.today() - timedelta(days=1)

    response = client.post(
        "/api/appointments",
        json={
            "service_id": 1,
            "appointment_date": yesterday.isoformat(),
            "start_time": "10:00"
        },
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 400
    assert response.get_json()["message"] == (
        "Invalid appointment date."
    )


# Invalid appointment dates must be rejected.
def test_invalid_availability_date():

    client = app.test_client()

    response = client.get(
        "/api/services/1/availability?date=invalid"
    )

    assert response.status_code == 400


# Test successful booking, availability and conflict prevention.
def test_booking_integration():

    connection = get_db_connection()

    cursor = connection.cursor()

    user_ids = []
    service_ids = []

    try:

        # Create temporary provider and customer accounts.
        for role in ["provider", "customer"]:

            cursor.execute("""
                INSERT INTO users
                (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
            """, (
                "Test " + role,
                f"test-{uuid4().hex}@example.com",
                generate_password_hash("TestPassword123!"),
                role
            ))

            user_ids.append(cursor.lastrowid)

        provider_id, customer_id = user_ids

        # Create two services belonging to the same provider.
        for name in ["Test Haircut", "Test Styling"]:

            cursor.execute("""
                INSERT INTO services
                (
                    provider_id,
                    name,
                    category,
                    duration_minutes,
                    price,
                    description
                )
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                provider_id,
                name,
                "Barber",
                30,
                "25.00",
                "Temporary test service"
            ))

            service_ids.append(cursor.lastrowid)

        connection.commit()

        client = app.test_client()

        # Simulate an authenticated customer session.
        with client.session_transaction() as session:

            session["user_id"] = customer_id

            session["role"] = "customer"

        token = client.get(
            "/api/csrf"
        ).get_json()["csrf_token"]

        headers = {"X-CSRFToken": token}

        tomorrow = (
            date.today() + timedelta(days=1)
        ).isoformat()

        service_id = service_ids[0]

        availability_url = (
            f"/api/services/{service_id}/availability"
            f"?date={tomorrow}"
        )

        # Verify that the time is initially available.
        response = client.get(availability_url)

        assert response.status_code == 200

        assert "10:00" in response.get_json()["available_slots"]

        data = {
            "service_id": service_id,
            "appointment_date": tomorrow,
            "start_time": "10:00"
        }

        # Create the first appointment.
        response = client.post(
            "/api/appointments",
            json=data,
            headers=headers
        )

        assert response.status_code == 201

        # Verify that the booked slot is no longer available.
        response = client.get(availability_url)

        assert "10:00" not in response.get_json()["available_slots"]

        # Attempt to book the same appointment again.
        response = client.post(
            "/api/appointments",
            json=data,
            headers=headers
        )

        assert response.status_code == 409

        # Attempt to book a different service with the same provider.
        data["service_id"] = service_ids[1]

        response = client.post(
            "/api/appointments",
            json=data,
            headers=headers
        )

        assert response.status_code == 409

        # An adjacent appointment should be allowed.
        data["start_time"] = "10:30"

        response = client.post(
            "/api/appointments",
            json=data,
            headers=headers
        )

        assert response.status_code == 201

    finally:

        connection.rollback()

        # Remove temporary appointments before deleting services.
        for service_id in service_ids:

            cursor.execute("""
                DELETE FROM appointments
                WHERE service_id = %s
            """, (service_id,))

            cursor.execute("""
                DELETE FROM services
                WHERE id = %s
            """, (service_id,))

        # Remove the temporary test accounts.
        for user_id in user_ids:

            cursor.execute("""
                DELETE FROM users
                WHERE id = %s
            """, (user_id,))

        connection.commit()

        cursor.close()
        connection.close()


# Guests must not be allowed to view private appointments.
def test_guest_view_appointments():

    client = app.test_client()

    response = client.get("/api/appointments")

    assert response.status_code == 401


# Guests must not be allowed to cancel appointments.
def test_guest_cancel_appointment():

    client = app.test_client()

    token = client.get(
        "/api/csrf"
    ).get_json()["csrf_token"]

    response = client.patch(
        "/api/appointments/1/cancel",
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 401


# Customers must be able to retrieve their appointments.
def test_customer_view_appointments():

    client = app.test_client()

    with client.session_transaction() as session:

        session["user_id"] = 1
        session["role"] = "customer"

    response = client.get("/api/appointments")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)


# Providers must be able to retrieve their appointments.
def test_provider_view_appointments():

    client = app.test_client()

    with client.session_transaction() as session:

        session["user_id"] = 1
        session["role"] = "provider"

    response = client.get("/api/appointments")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)


#Automated integration test
# Test appointment ownership, cancellation and availability.
def test_appointment_management_integration():

    connection = get_db_connection()

    cursor = connection.cursor()

    user_ids = []

    service_id = None

    try:

        # Create a provider and two separate customers.
        for role in ["provider", "customer", "customer"]:

            cursor.execute("""
                INSERT INTO users
                (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
            """, (
                "Test " + role,
                f"test-{uuid4().hex}@example.com",
                generate_password_hash("TestPassword123!"),
                role
            ))

            user_ids.append(cursor.lastrowid)

        provider_id, customer_id, other_customer_id = user_ids

        # Create a temporary service for testing.
        cursor.execute("""
            INSERT INTO services
            (
                provider_id,
                name,
                category,
                duration_minutes,
                price,
                description
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            provider_id,
            "Test Appointment Service",
            "Testing",
            30,
            "20.00",
            "Temporary service"
        ))

        service_id = cursor.lastrowid

        connection.commit()

        client = app.test_client()

        # Authenticate as the first customer.
        with client.session_transaction() as session:

            session["user_id"] = customer_id

            session["role"] = "customer"

        token = client.get(
            "/api/csrf"
        ).get_json()["csrf_token"]

        headers = {"X-CSRFToken": token}

        tomorrow = (
            date.today() + timedelta(days=1)
        ).isoformat()

        # Create an appointment using the booking API.
        response = client.post(
            "/api/appointments",
            json={
                "service_id": service_id,
                "appointment_date": tomorrow,
                "start_time": "10:00"
            },
            headers=headers
        )

        assert response.status_code == 201

        appointment_id = response.get_json()["appointment_id"]

        # Verify the customer can see their appointment.
        response = client.get("/api/appointments")

        assert response.status_code == 200

        assert any(
            item["id"] == appointment_id
            for item in response.get_json()
        )

        # Switch to a different customer.
        with client.session_transaction() as session:

            session["user_id"] = other_customer_id

            session["role"] = "customer"

        # The other customer must not see the appointment.
        response = client.get("/api/appointments")

        assert not any(
            item["id"] == appointment_id
            for item in response.get_json()
        )

        # The other customer must not cancel the appointment.
        response = client.patch(
            f"/api/appointments/{appointment_id}/cancel",
            headers=headers
        )

        assert response.status_code == 404

        # Switch to the service provider.
        with client.session_transaction() as session:

            session["user_id"] = provider_id

            session["role"] = "provider"

        # The provider should see the appointment.
        response = client.get("/api/appointments")

        assert any(
            item["id"] == appointment_id
            for item in response.get_json()
        )

        # Switch back to the appointment owner.
        with client.session_transaction() as session:

            session["user_id"] = customer_id

            session["role"] = "customer"

        # Cancel the appointment.
        response = client.patch(
            f"/api/appointments/{appointment_id}/cancel",
            headers=headers
        )

        assert response.status_code == 200

        # Verify that the appointment remains in the history.
        response = client.get("/api/appointments")

        appointment = next(
            item for item in response.get_json()
            if item["id"] == appointment_id
        )

        assert appointment["status"] == "cancelled"

        # Verify that the cancelled time becomes available.
        response = client.get(
            f"/api/services/{service_id}/availability"
            f"?date={tomorrow}"
        )

        assert response.status_code == 200

        assert "10:00" in response.get_json()["available_slots"]

        # Prevent repeated cancellation.
        response = client.patch(
            f"/api/appointments/{appointment_id}/cancel",
            headers=headers
        )

        assert response.status_code == 409

    finally:

        # Remove temporary testing data.
        connection.rollback()

        if service_id is not None:

            cursor.execute("""
                DELETE FROM appointments
                WHERE service_id = %s
            """, (service_id,))

            cursor.execute("""
                DELETE FROM services
                WHERE id = %s
            """, (service_id,))

        for user_id in user_ids:

            cursor.execute("""
                DELETE FROM users
                WHERE id = %s
            """, (user_id,))

        connection.commit()

        cursor.close()

        connection.close()
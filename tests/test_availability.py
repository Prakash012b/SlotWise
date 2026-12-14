from app import app
from datetime import date, timedelta
from uuid import uuid4
from werkzeug.security import generate_password_hash
from db import get_db_connection


# TEST 1: Guests cannot access provider availability.
def test_guest_availability_access():

    client = app.test_client()

    response = client.get("/api/provider/availability")

    assert response.status_code == 401


# TEST 2: Customers cannot manage provider working hours.
def test_customer_availability_access():

    client = app.test_client()

    with client.session_transaction() as session:

        session["user_id"] = 1
        session["role"] = "customer"

    response = client.get("/api/provider/availability")

    assert response.status_code == 403


# TEST 3: Reject invalid working hours.
def test_invalid_working_hours():

    client = app.test_client()

    with client.session_transaction() as session:

        session["user_id"] = 1
        session["role"] = "provider"

    # Obtain a CSRF token for the protected request.
    token = client.get(
        "/api/csrf"
    ).get_json()["csrf_token"]

    response = client.put(
        "/api/provider/availability",
        json={
            "opening_time": "17:00",
            "closing_time": "09:00"
        },
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 400


# TEST 4: Verify provider working hours are integrated
# with appointment booking and rescheduling.
def test_provider_availability_integration():

    connection = get_db_connection()

    cursor = connection.cursor()

    user_ids = []

    service_id = None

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

        # Create a temporary 30-minute service.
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
            "Availability Test Service",
            "Testing",
            30,
            "20.00",
            "Temporary service"
        ))

        service_id = cursor.lastrowid

        connection.commit()

        client = app.test_client()

        # Authenticate as the temporary provider.
        with client.session_transaction() as session:

            session["user_id"] = provider_id
            session["role"] = "provider"

        token = client.get(
            "/api/csrf"
        ).get_json()["csrf_token"]

        headers = {"X-CSRFToken": token}

        # Verify the default working hours.
        response = client.get(
            "/api/provider/availability"
        )

        assert response.status_code == 200

        assert response.get_json()["opening_time"] == "09:00"

        assert response.get_json()["closing_time"] == "17:00"

        # Update the provider's working hours.
        response = client.put(
            "/api/provider/availability",
            json={
                "opening_time": "10:00",
                "closing_time": "15:00"
            },
            headers=headers
        )

        assert response.status_code == 200

        # Verify the updated working hours are saved.
        response = client.get(
            "/api/provider/availability"
        )

        assert response.status_code == 200

        assert response.get_json()["opening_time"] == "10:00"

        assert response.get_json()["closing_time"] == "15:00"

        # Select a future appointment date.
        tomorrow = (
            date.today() + timedelta(days=1)
        ).isoformat()

        # Verify available slots use the new working hours.
        response = client.get(
            f"/api/services/{service_id}/availability"
            f"?date={tomorrow}"
        )

        assert response.status_code == 200

        slots = response.get_json()["available_slots"]

        assert len(slots) == 10

        assert "09:00" not in slots

        assert "10:00" in slots

        assert "14:30" in slots

        assert "15:00" not in slots

        # Switch to the temporary customer account.
        with client.session_transaction() as session:

            session["user_id"] = customer_id
            session["role"] = "customer"

        # Reject bookings outside working hours.
        response = client.post(
            "/api/appointments",
            json={
                "service_id": service_id,
                "appointment_date": tomorrow,
                "start_time": "09:00"
            },
            headers=headers
        )

        assert response.status_code == 400

        # Accept bookings within working hours.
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

        # Reject rescheduling outside working hours.
        response = client.patch(
            f"/api/appointments/{appointment_id}/reschedule",
            json={
                "appointment_date": tomorrow,
                "start_time": "09:00"
            },
            headers=headers
        )

        assert response.status_code == 400

        # Switch back to the provider account.
        with client.session_transaction() as session:

            session["user_id"] = provider_id
            session["role"] = "provider"

        # Reject working hours that conflict with
        # an existing customer appointment.
        response = client.put(
            "/api/provider/availability",
            json={
                "opening_time": "11:00",
                "closing_time": "15:00"
            },
            headers=headers
        )

        assert response.status_code == 409

        # Verify the rejected change was not saved.
        response = client.get(
            "/api/provider/availability"
        )

        assert response.status_code == 200

        assert response.get_json()["opening_time"] == "10:00"

        assert response.get_json()["closing_time"] == "15:00"

    finally:

        # Roll back any unfinished transaction.
        connection.rollback()

        # Delete only the temporary testing records.
        if service_id is not None:

            cursor.execute("""
                DELETE FROM appointments
                WHERE service_id = %s
            """, (service_id,))

            cursor.execute("""
                DELETE FROM services
                WHERE id = %s
            """, (service_id,))

        # Remove temporary provider and customer accounts.
        for user_id in user_ids:

            cursor.execute("""
                DELETE FROM users
                WHERE id = %s
            """, (user_id,))

        connection.commit()

        # Close database resources.
        cursor.close()

        connection.close()
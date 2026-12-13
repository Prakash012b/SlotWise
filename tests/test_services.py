from app import app
from uuid import uuid4
from werkzeug.security import generate_password_hash
from db import get_db_connection



# Guests must not manage provider services.
def test_guest_provider_services():
    client = app.test_client()

    response = client.get("/api/provider/services")

    assert response.status_code == 401


# Customers must not access provider services.
def test_customer_provider_services():
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "customer"

    response = client.get("/api/provider/services")

    assert response.status_code == 403


# Invalid service information must be rejected.
def test_invalid_service():
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "provider"

    token = client.get("/api/csrf").get_json()["csrf_token"]

    response = client.post(
        "/api/services",
        json={
            "name": "",
            "category": "Barber",
            "duration_minutes": -30,
            "price": -20,
            "description": "Invalid service"
        },
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 400
    assert response.get_json()["message"] == "Invalid service details."


def test_service_crud():

    connection = get_db_connection()
    cursor = connection.cursor()

    provider_ids = []

    try:

        # Create two temporary provider accounts.
        for number in range(2):

            email = f"test-{uuid4().hex}@example.com"

            cursor.execute("""
                INSERT INTO users
                (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
            """, (
                f"Test Provider {number}",
                email,
                generate_password_hash("TestPassword123!"),
                "provider"
            ))

            provider_ids.append(cursor.lastrowid)

        connection.commit()

        client = app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = provider_ids[0]
            session["role"] = "provider"

        token = client.get("/api/csrf").get_json()["csrf_token"]

        headers = {"X-CSRFToken": token}

        data = {
            "name": "Test Haircut",
            "category": "Barber",
            "duration_minutes": 30,
            "price": "25.00",
            "description": "Temporary test service"
        }

        # CREATE
        response = client.post(
            "/api/services",
            json=data,
            headers=headers
        )

        assert response.status_code == 201

        service_id = response.get_json()["id"]

        # READ
        response = client.get("/api/provider/services")

        assert response.status_code == 200

        assert any(
            service["id"] == service_id
            for service in response.get_json()
        )

        # UPDATE
        data["price"] = "30.00"

        response = client.put(
            f"/api/services/{service_id}",
            json=data,
            headers=headers
        )

        assert response.status_code == 200

        response = client.get("/api/provider/services")

        updated = next(
            service for service in response.get_json()
            if service["id"] == service_id
        )

        assert float(updated["price"]) == 30.00

        # Switch to another provider.
        with client.session_transaction() as session:
            session["user_id"] = provider_ids[1]

        response = client.get("/api/provider/services")

        assert all(
            service["id"] != service_id
            for service in response.get_json()
        )

        # Another provider must not update this service.
        response = client.put(
            f"/api/services/{service_id}",
            json=data,
            headers=headers
        )

        assert response.status_code == 404

        # Another provider must not delete this service.
        response = client.delete(
            f"/api/services/{service_id}",
            headers=headers
        )

        assert response.status_code == 404

        # Return to the service owner.
        with client.session_transaction() as session:
            session["user_id"] = provider_ids[0]

        # DELETE
        response = client.delete(
            f"/api/services/{service_id}",
            headers=headers
        )

        assert response.status_code == 200

        response = client.get("/api/provider/services")

        assert all(
            service["id"] != service_id
            for service in response.get_json()
        )

    finally:

        connection.rollback()

        # Remove temporary test records.
        for provider_id in provider_ids:

            cursor.execute("""
                DELETE FROM services
                WHERE provider_id = %s
            """, (provider_id,))

            cursor.execute("""
                DELETE FROM users
                WHERE id = %s
            """, (provider_id,))

        connection.commit()

        cursor.close()
        connection.close()
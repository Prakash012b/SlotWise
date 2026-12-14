from app import app
from uuid import uuid4
from werkzeug.security import generate_password_hash
from db import get_db_connection


# TEST 1: Guests cannot update a profile.
def test_guest_profile_update():

    client = app.test_client()

    token = client.get(
        "/api/csrf"
    ).get_json()["csrf_token"]

    response = client.put(
        "/api/profile",
        json={
            "full_name": "Test User",
            "email": "test@example.com"
        },
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 401


# TEST 2: Reject invalid profile information.
def test_invalid_profile_update():

    client = app.test_client()

    with client.session_transaction() as session:

        session["user_id"] = 1
        session["role"] = "customer"

    token = client.get(
        "/api/csrf"
    ).get_json()["csrf_token"]

    response = client.put(
        "/api/profile",
        json={
            "full_name": "",
            "email": "invalid-email"
        },
        headers={"X-CSRFToken": token}
    )

    assert response.status_code == 400


# TEST 3: Verify profile updates and account security.
def test_profile_update_integration():

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    user_ids = []

    try:

        # Generate unique email addresses for testing.
        original_email = f"test-{uuid4().hex}@example.com"

        other_email = f"test-{uuid4().hex}@example.com"

        updated_email = f"updated-{uuid4().hex}@example.com"

        password_hash = generate_password_hash(
            "TestPassword123!"
        )

        # Create a temporary customer and provider.
        for email, role in [
            (original_email, "customer"),
            (other_email, "provider")
        ]:

            cursor.execute("""
                INSERT INTO users
                (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
            """, (
                "Test User",
                email,
                password_hash,
                role
            ))

            user_ids.append(cursor.lastrowid)

        customer_id, provider_id = user_ids

        connection.commit()

        client = app.test_client()

        # Authenticate as the customer.
        with client.session_transaction() as session:

            session["user_id"] = customer_id
            session["role"] = "customer"
            session["full_name"] = "Test User"

        token = client.get(
            "/api/csrf"
        ).get_json()["csrf_token"]

        headers = {"X-CSRFToken": token}

        # Update the customer's profile.
        response = client.put(
            "/api/profile",
            json={
                "full_name": "Updated Customer",
                "email": updated_email
            },
            headers=headers
        )

        assert response.status_code == 200

        # Verify the updated profile.
        response = client.get("/api/profile")

        assert response.status_code == 200

        profile = response.get_json()

        assert profile["full_name"] == "Updated Customer"

        assert profile["email"] == updated_email

        assert profile["role"] == "customer"

        # Verify the session name was also updated.
        response = client.get("/api/session")

        assert response.get_json()["full_name"] == (
            "Updated Customer"
        )

        # Prevent duplicate email addresses.
        response = client.put(
            "/api/profile",
            json={
                "full_name": "Updated Customer",
                "email": other_email
            },
            headers=headers
        )

        assert response.status_code == 409

        # Prevent changing roles or another user's account.
        response = client.put(
            "/api/profile",
            json={
                "full_name": "Updated Customer",
                "email": updated_email,
                "role": "provider",
                "user_id": provider_id
            },
            headers=headers
        )

        assert response.status_code == 400

        # Verify the customer role and email remain unchanged.
        response = client.get("/api/profile")

        assert response.get_json()["role"] == "customer"

        assert response.get_json()["email"] == updated_email

        # Switch to the provider account.
        with client.session_transaction() as session:

            session["user_id"] = provider_id
            session["role"] = "provider"

        # Providers can also update their own profiles.
        response = client.put(
            "/api/profile",
            json={
                "full_name": "Updated Provider",
                "email": other_email
            },
            headers=headers
        )

        assert response.status_code == 200

        response = client.get("/api/profile")

        assert response.get_json()["full_name"] == (
            "Updated Provider"
        )

        assert response.get_json()["role"] == "provider"

        # Verify the original password still works.
        response = client.post(
            "/api/login",
            json={
                "email": updated_email,
                "password": "TestPassword123!"
            },
            headers=headers
        )

        assert response.status_code == 200

        assert response.get_json()["role"] == "customer"

    finally:

        # Remove temporary testing accounts.
        connection.rollback()

        for user_id in user_ids:

            cursor.execute("""
                DELETE FROM users
                WHERE id = %s
            """, (user_id,))

        connection.commit()

        cursor.close()

        connection.close()
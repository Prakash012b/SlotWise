from app import app


def test_api_health():
    # Create a temporary Flask test client.
    client = app.test_client()

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_guest_session():
    client = app.test_client()

    response = client.get("/api/session")

    assert response.status_code == 200
    assert response.get_json()["authenticated"] is False


def test_guest_profile_access():
    client = app.test_client()

    response = client.get("/api/profile")

    assert response.status_code == 401

def test_services_api():

    client = app.test_client()

    response = client.get("/api/services")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)


def test_csrf_protection():

    client = app.test_client()

    response = client.post("/api/login", json={
        "email": "test@example.com",
        "password": "Password123"
    })

    assert response.status_code == 400


def test_invalid_registration():

    client = app.test_client()

    token_response = client.get("/api/csrf")

    token = token_response.get_json()["csrf_token"]

    response = client.post(
        "/api/register",
        json={
            "full_name": "Test Customer",
            "email": "test@example.com",
            "password": "123",
            "confirm_password": "123",
            "role": "customer"
        },
        headers={
            "X-CSRFToken": token
        }
    )

    assert response.status_code == 400


def test_invalid_role():

    client = app.test_client()

    token = client.get("/api/csrf").get_json()["csrf_token"]

    response = client.post(
        "/api/register",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
            "role": "admin"
        },
        headers={
            "X-CSRFToken": token
        }
    )

    assert response.status_code == 400
    
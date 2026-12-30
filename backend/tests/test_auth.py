# ==========================================
# USER REGISTRATION TESTS
# ==========================================

def test_register_user(client, test_user):

    response = client.post(
        "/register",
        json=test_user
    )

    assert response.status_code in (200, 201)

    data = response.json()

    assert data["name"] == test_user["name"]
    assert data["email"] == test_user["email"]
    assert "id" in data
    assert "password" not in data
    assert "hashed_password" not in data


def test_duplicate_email(client, test_user, registered_user):

    response = client.post(
        "/register",
        json=test_user
    )

    assert response.status_code == 409


def test_invalid_email(client, test_user):

    payload = {
        **test_user,
        "email": "invalid-email"
    }

    response = client.post(
        "/register",
        json=payload
    )

    assert response.status_code == 422


def test_short_password(client, test_user):

    payload = {
        **test_user,
        "password": "123"
    }

    response = client.post(
        "/register",
        json=payload
    )

    assert response.status_code == 422


def test_missing_name(client, test_user):

    payload = test_user.copy()

    del payload["name"]

    response = client.post(
        "/register",
        json=payload
    )

    assert response.status_code == 422


# ==========================================
# USER LOGIN TESTS
# ==========================================

def test_login_success(client, test_user, registered_user):

    response = client.post(
        "/login",
        json={
            "email": test_user["email"],
            "password": test_user["password"]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["access_token"]
    assert data["token_type"].lower() == "bearer"


def test_login_wrong_password(
    client,
    test_user,
    registered_user
):

    response = client.post(
        "/login",
        json={
            "email": test_user["email"],
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_login_nonexistent_user(client):

    response = client.post(
        "/login",
        json={
            "email": "unknown@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 401


# ==========================================
# JWT AUTHENTICATION TESTS
# ==========================================

def test_get_current_user(
    client,
    auth_headers,
    test_user
):

    response = client.get(
        "/me",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == test_user["name"]
    assert data["email"] == test_user["email"]
    assert "hashed_password" not in data


def test_missing_token(client):

    response = client.get("/me")

    assert response.status_code == 401


def test_invalid_token(client):

    response = client.get(
        "/me",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 401


def test_unauthorized_applications(client):

    response = client.get("/applications")

    assert response.status_code == 401


def test_unauthorized_dashboard(client):

    response = client.get("/dashboard")

    assert response.status_code == 401


def test_unauthorized_activities(client):

    response = client.get("/activities")

    assert response.status_code == 401
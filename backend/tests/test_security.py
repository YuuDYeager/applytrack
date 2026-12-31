import jwt

from datetime import datetime, timedelta, timezone

from auth import (
    SECRET_KEY,
    ALGORITHM,
    TOKEN_ISSUER,
    TOKEN_AUDIENCE,
    create_access_token
)


# ==========================================
# PATCH ENDPOINT TESTS
# ==========================================

def test_patch_application_status(
    client,
    auth_headers,
    created_application
):
    application_id = created_application["id"]

    response = client.patch(
        f"/applications/{application_id}/status",
        json={"status": "Interview"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Interview"


def test_patch_preserves_other_fields(
    client,
    auth_headers,
    created_application
):
    application_id = created_application["id"]

    response = client.patch(
        f"/applications/{application_id}/status",
        json={"status": "Offer"},
        headers=auth_headers
    )

    assert response.status_code == 200

    updated = response.json()

    for field, value in created_application.items():
        if field != "status":
            assert updated[field] == value


def test_patch_invalid_status(
    client,
    auth_headers,
    created_application
):
    response = client.patch(
        f"/applications/{created_application['id']}/status",
        json={"status": "InvalidStatus"},
        headers=auth_headers
    )

    assert response.status_code == 422


def test_patch_missing_status(
    client,
    auth_headers,
    created_application
):
    response = client.patch(
        f"/applications/{created_application['id']}/status",
        json={},
        headers=auth_headers
    )

    assert response.status_code == 422


def test_patch_rejects_extra_fields(
    client,
    auth_headers,
    created_application
):
    response = client.patch(
        f"/applications/{created_application['id']}/status",
        json={
            "status": "Interview",
            "company_name": "Unauthorized Change"
        },
        headers=auth_headers
    )

    assert response.status_code == 422


def test_patch_requires_authentication(
    client,
    created_application
):
    response = client.patch(
        f"/applications/{created_application['id']}/status",
        json={"status": "Offer"}
    )

    assert response.status_code == 401


def test_patch_nonexistent_application(
    client,
    auth_headers
):
    response = client.patch(
        "/applications/999999/status",
        json={"status": "Offer"},
        headers=auth_headers
    )

    assert response.status_code == 404


def test_patch_invalid_application_id(
    client,
    auth_headers
):
    response = client.patch(
        "/applications/-1/status",
        json={"status": "Offer"},
        headers=auth_headers
    )

    assert response.status_code == 422


def test_patch_creates_activity_log(
    client,
    auth_headers,
    created_application
):
    response = client.patch(
        f"/applications/{created_application['id']}/status",
        json={"status": "Interview"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = client.get(
        "/activities",
        headers=auth_headers
    ).json()

    matching = [
        activity
        for activity in activities
        if activity["action"] == "STATUS_CHANGED"
    ]

    assert len(matching) == 1
    assert matching[0]["old_status"] == "Applied"
    assert matching[0]["new_status"] == "Interview"


def test_patch_same_status_no_duplicate_activity(
    client,
    auth_headers,
    created_application
):
    application_id = created_application["id"]

    for _ in range(2):
        response = client.patch(
            f"/applications/{application_id}/status",
            json={"status": "Interview"},
            headers=auth_headers
        )

        assert response.status_code == 200

    activities = client.get(
        "/activities",
        headers=auth_headers
    ).json()

    matching = [
        activity
        for activity in activities
        if activity["action"] == "STATUS_CHANGED"
    ]

    assert len(matching) == 1


def test_patch_cannot_modify_another_users_application(
    client,
    created_application
):
    registration = client.post(
        "/register",
        json={
            "name": "Second User",
            "email": "securitysecond@example.com",
            "password": "SecondPassword123"
        }
    )

    assert registration.status_code == 201

    login = client.post(
        "/login",
        json={
            "email": "securitysecond@example.com",
            "password": "SecondPassword123"
        }
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.patch(
        f"/applications/{created_application['id']}/status",
        json={"status": "Offer"},
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 404


# ==========================================
# JWT SECURITY HELPERS
# ==========================================

def make_token_payload(user_id):

    now = datetime.now(timezone.utc)

    return {
        "sub": str(user_id),
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(minutes=60),
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE
    }


def token_headers(token):

    return {
        "Authorization": f"Bearer {token}"
    }


# ==========================================
# JWT SECURITY TESTS
# ==========================================

def test_expired_token(
    client,
    registered_user
):
    payload = make_token_payload(
        registered_user["id"]
    )

    now = datetime.now(timezone.utc)

    payload["iat"] = now - timedelta(hours=2)
    payload["nbf"] = now - timedelta(hours=2)
    payload["exp"] = now - timedelta(hours=1)

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_invalid_token_signature(
    client,
    registered_user
):
    payload = make_token_payload(
        registered_user["id"]
    )

    token = jwt.encode(
        payload,
        "incorrect-test-secret-key-123456789",
        algorithm=ALGORITHM
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_invalid_token_issuer(
    client,
    registered_user
):
    payload = make_token_payload(
        registered_user["id"]
    )

    payload["iss"] = "unknown-issuer"

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_invalid_token_audience(
    client,
    registered_user
):
    payload = make_token_payload(
        registered_user["id"]
    )

    payload["aud"] = "unknown-client"

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_missing_expiration_claim(
    client,
    registered_user
):
    payload = make_token_payload(
        registered_user["id"]
    )

    del payload["exp"]

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_invalid_token_subject(client):

    token = create_access_token(
        {"sub": "not-a-user-id"}
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_negative_token_subject(client):

    token = create_access_token(
        {"sub": "-1"}
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_nonexistent_token_user(client):

    token = create_access_token(
        {"sub": "999999"}
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_future_token(client, registered_user):

    payload = make_token_payload(
        registered_user["id"]
    )

    payload["nbf"] = (
        datetime.now(timezone.utc)
        + timedelta(hours=1)
    )

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 401


def test_valid_token_claims(
    client,
    registered_user
):
    token = create_access_token({
        "sub": str(registered_user["id"])
    })

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=TOKEN_ISSUER,
        audience=TOKEN_AUDIENCE
    )

    assert payload["iss"] == TOKEN_ISSUER
    assert payload["aud"] == TOKEN_AUDIENCE
    assert payload["exp"] > payload["iat"]

    response = client.get(
        "/me",
        headers=token_headers(token)
    )

    assert response.status_code == 200


# ==========================================
# CORS SECURITY TESTS
# ==========================================

def test_allowed_cors_origin(client):

    response = client.options(
        "/applications",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization"
        }
    )

    assert response.status_code == 200

    assert response.headers.get(
        "access-control-allow-origin"
    ) == "http://localhost:5173"


def test_disallowed_cors_origin(client):

    response = client.options(
        "/applications",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "GET"
        }
    )

    assert response.status_code == 400

    assert (
        "access-control-allow-origin"
        not in response.headers
    )


def test_cors_allows_patch(client):

    response = client.options(
        "/applications/1/status",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers":
                "authorization,content-type"
        }
    )

    assert response.status_code == 200

    assert "PATCH" in response.headers.get(
        "access-control-allow-methods",
        ""
    )


# ==========================================
# SECURITY RESPONSE HEADER TESTS
# ==========================================

def test_security_response_headers(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.headers[
        "x-content-type-options"
    ] == "nosniff"

    assert response.headers[
        "x-frame-options"
    ] == "DENY"

    assert response.headers[
        "referrer-policy"
    ] == "no-referrer"

    assert response.headers[
        "cache-control"
    ] == "no-store"
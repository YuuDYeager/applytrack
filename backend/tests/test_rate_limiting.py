from main import LOGIN_RATE_LIMIT, REGISTER_RATE_LIMIT


# ==========================================
# TEST CONFIGURATION
# ==========================================

INVALID_LOGIN = {
    "email": "unknown@example.com",
    "password": "IncorrectPassword123"
}


def register_test_user(client, number):

    return client.post(
        "/register",
        json={
            "name": f"Rate Limit User {number}",
            "email": f"ratelimit{number}@example.com",
            "password": "TestPassword123"
        }
    )


# ==========================================
# VERIFY RATE LIMIT CONFIGURATION
# ==========================================

def test_rate_limit_configuration():

    assert LOGIN_RATE_LIMIT == "5/minute"

    assert REGISTER_RATE_LIMIT == "3/minute"


# ==========================================
# LOGIN RATE LIMIT TESTS
# ==========================================

def test_first_five_login_attempts_allowed(
    rate_limited_client
):

    for _ in range(5):

        response = rate_limited_client.post(
            "/login",
            json=INVALID_LOGIN
        )

        assert response.status_code == 401


def test_sixth_login_attempt_blocked(
    rate_limited_client
):

    for _ in range(5):

        response = rate_limited_client.post(
            "/login",
            json=INVALID_LOGIN
        )

        assert response.status_code == 401

    response = rate_limited_client.post(
        "/login",
        json=INVALID_LOGIN
    )

    assert response.status_code == 429


# ==========================================
# REGISTRATION RATE LIMIT TESTS
# ==========================================

def test_first_three_registrations_allowed(
    rate_limited_client
):

    for number in range(3):

        response = register_test_user(
            rate_limited_client,
            number
        )

        assert response.status_code == 201


def test_fourth_registration_blocked(
    rate_limited_client
):

    for number in range(3):

        response = register_test_user(
            rate_limited_client,
            number
        )

        assert response.status_code == 201

    response = register_test_user(
        rate_limited_client,
        4
    )

    assert response.status_code == 429


# ==========================================
# INDEPENDENT ENDPOINT LIMITS
# ==========================================

def test_login_and_registration_limits_independent(
    rate_limited_client
):

    for _ in range(5):

        rate_limited_client.post(
            "/login",
            json=INVALID_LOGIN
        )

    blocked_login = rate_limited_client.post(
        "/login",
        json=INVALID_LOGIN
    )

    assert blocked_login.status_code == 429

    registration = register_test_user(
        rate_limited_client,
        1
    )

    assert registration.status_code == 201


# ==========================================
# HEALTH ENDPOINT UNAFFECTED
# ==========================================

def test_health_endpoint_unaffected(
    rate_limited_client
):

    for _ in range(6):

        rate_limited_client.post(
            "/login",
            json=INVALID_LOGIN
        )

    for _ in range(10):

        response = rate_limited_client.get(
            "/health"
        )

        assert response.status_code == 200

        assert response.json()["status"] == "healthy"


# ==========================================
# RATE LIMIT ERROR MESSAGE
# ==========================================

def test_rate_limit_error_message(
    rate_limited_client
):

    for _ in range(5):

        rate_limited_client.post(
            "/login",
            json=INVALID_LOGIN
        )

    response = rate_limited_client.post(
        "/login",
        json=INVALID_LOGIN
    )

    assert response.status_code == 429

    assert response.json()["detail"] == (
        "Too many requests. "
        "Please wait before trying again."
    )


# ==========================================
# SECURITY HEADERS ON BLOCKED REQUESTS
# ==========================================

def test_rate_limit_security_headers(
    rate_limited_client
):

    for _ in range(5):

        rate_limited_client.post(
            "/login",
            json=INVALID_LOGIN
        )

    response = rate_limited_client.post(
        "/login",
        json=INVALID_LOGIN
    )

    assert response.status_code == 429

    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    assert response.headers[
        "X-Frame-Options"
    ] == "DENY"

    assert response.headers[
        "Cache-Control"
    ] == "no-store"


# ==========================================
# ORDINARY TEST CLIENT ISOLATION
# ==========================================

def test_ordinary_client_not_rate_limited(
    client
):

    for _ in range(7):

        response = client.post(
            "/login",
            json=INVALID_LOGIN
        )

        assert response.status_code == 401


# ==========================================
# SUCCESSFUL LOGINS COUNT TOWARDS LIMIT
# ==========================================

def test_successful_logins_count_towards_limit(
    rate_limited_client,
    test_user
):

    registration = rate_limited_client.post(
        "/register",
        json=test_user
    )

    assert registration.status_code == 201

    credentials = {
        "email": test_user["email"],
        "password": test_user["password"]
    }

    for _ in range(5):

        response = rate_limited_client.post(
            "/login",
            json=credentials
        )

        assert response.status_code == 200

    response = rate_limited_client.post(
        "/login",
        json=credentials
    )

    assert response.status_code == 429
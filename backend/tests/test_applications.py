# ==========================================
# CREATE APPLICATION TESTS
# ==========================================

def test_create_application(
    client,
    auth_headers,
    sample_application
):
    response = client.post(
        "/applications",
        json=sample_application,
        headers=auth_headers
    )

    assert response.status_code in (200, 201)

    data = response.json()

    assert data["company_name"] == "Google"
    assert data["job_title"] == "Data Analyst"
    assert data["status"] == "Applied"
    assert "id" in data
    assert "user_id" in data


def test_create_application_without_token(
    client,
    sample_application
):
    response = client.post(
        "/applications",
        json=sample_application
    )

    assert response.status_code == 401


def test_create_application_missing_company(
    client,
    auth_headers,
    sample_application
):
    payload = sample_application.copy()

    del payload["company_name"]

    response = client.post(
        "/applications",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 422


def test_create_application_invalid_status(
    client,
    auth_headers,
    sample_application
):
    payload = {
        **sample_application,
        "status": "InvalidStatus"
    }

    response = client.post(
        "/applications",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 422


def test_create_application_invalid_date(
    client,
    auth_headers,
    sample_application
):
    payload = {
        **sample_application,
        "applied_date": "invalid-date"
    }

    response = client.post(
        "/applications",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 422


# ==========================================
# READ APPLICATION TESTS
# ==========================================

def test_get_empty_applications(
    client,
    auth_headers
):
    response = client.get(
        "/applications",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []


def test_get_all_applications(
    client,
    auth_headers,
    created_application
):
    response = client.get(
        "/applications",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == created_application["id"]


def test_get_single_application(
    client,
    auth_headers,
    created_application
):
    application_id = created_application["id"]

    response = client.get(
        f"/applications/{application_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == application_id
    assert response.json()["company_name"] == "Google"


def test_get_nonexistent_application(
    client,
    auth_headers
):
    response = client.get(
        "/applications/999999",
        headers=auth_headers
    )

    assert response.status_code == 404


# ==========================================
# SEARCH AND FILTER TESTS
# ==========================================

def test_search_by_company(
    client,
    auth_headers,
    created_application
):
    response = client.get(
        "/applications",
        params={"search": "Google"},
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["company_name"] == "Google"


def test_search_by_job_title(
    client,
    auth_headers,
    created_application
):
    response = client.get(
        "/applications",
        params={"search": "Data Analyst"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_search_no_results(
    client,
    auth_headers,
    created_application
):
    response = client.get(
        "/applications",
        params={"search": "UnknownCompany"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []


def test_filter_by_status(
    client,
    auth_headers,
    created_application
):
    response = client.get(
        "/applications",
        params={"status": "Applied"},
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["status"] == "Applied"


def test_filter_no_matching_status(
    client,
    auth_headers,
    created_application
):
    response = client.get(
        "/applications",
        params={"status": "Offer"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []


# ==========================================
# UPDATE APPLICATION TESTS
# ==========================================

def test_update_application(
    client,
    auth_headers,
    sample_application,
    created_application
):
    application_id = created_application["id"]

    payload = {
        **sample_application,
        "salary": "10 LPA",
        "location": "Hyderabad"
    }

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["salary"] == "10 LPA"
    assert data["location"] == "Hyderabad"


def test_update_application_status(
    client,
    auth_headers,
    sample_application,
    created_application
):
    application_id = created_application["id"]

    payload = {
        **sample_application,
        "status": "Shortlisted"
    }

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Shortlisted"

    # Verify that the update was saved

    saved_response = client.get(
        f"/applications/{application_id}",
        headers=auth_headers
    )

    assert saved_response.status_code == 200
    assert saved_response.json()["status"] == "Shortlisted"


def test_schedule_interview(
    client,
    auth_headers,
    sample_application,
    created_application
):
    from datetime import datetime, timedelta, timezone

    application_id = created_application["id"]

    interview_date = (
        datetime.now(timezone.utc) + timedelta(days=7)
    ).replace(microsecond=0)

    payload = {
        **sample_application,
        "status": "Interview",
        "interview_date": interview_date.isoformat()
    }

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "Interview"
    assert data["interview_date"] is not None

    saved_date = datetime.fromisoformat(
        data["interview_date"].replace("Z", "+00:00")
    )

    assert saved_date == interview_date


def test_update_nonexistent_application(
    client,
    auth_headers,
    sample_application
):
    response = client.put(
        "/applications/999999",
        json=sample_application,
        headers=auth_headers
    )

    assert response.status_code == 404


# ==========================================
# DELETE APPLICATION TESTS
# ==========================================

def test_delete_application(
    client,
    auth_headers,
    created_application
):
    application_id = created_application["id"]

    response = client.delete(
        f"/applications/{application_id}",
        headers=auth_headers
    )

    assert response.status_code == 204

    get_response = client.get(
        f"/applications/{application_id}",
        headers=auth_headers
    )

    assert get_response.status_code == 404


def test_delete_nonexistent_application(
    client,
    auth_headers
):
    response = client.delete(
        "/applications/999999",
        headers=auth_headers
    )

    assert response.status_code == 404


# ==========================================
# SECOND USER AUTHENTICATION HELPER
# ==========================================

def get_second_user_headers(client):

    user = {
        "name": "Second Test User",
        "email": "seconduser@example.com",
        "password": "SecondPassword123"
    }

    register_response = client.post(
        "/register",
        json=user
    )

    assert register_response.status_code in (200, 201)

    login_response = client.post(
        "/login",
        json={
            "email": user["email"],
            "password": user["password"]
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


# ==========================================
# USER DATA ISOLATION TESTS
# ==========================================

def test_user_cannot_list_other_users_applications(
    client,
    created_application
):
    second_headers = get_second_user_headers(client)

    response = client.get(
        "/applications",
        headers=second_headers
    )

    assert response.status_code == 200
    assert response.json() == []


def test_user_cannot_read_other_users_application(
    client,
    created_application
):
    second_headers = get_second_user_headers(client)

    application_id = created_application["id"]

    response = client.get(
        f"/applications/{application_id}",
        headers=second_headers
    )

    assert response.status_code == 404


def test_user_cannot_update_other_users_application(
    client,
    auth_headers,
    sample_application,
    created_application
):
    second_headers = get_second_user_headers(client)

    application_id = created_application["id"]

    payload = {
        **sample_application,
        "status": "Rejected"
    }

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=second_headers
    )

    assert response.status_code == 404

    owner_response = client.get(
        f"/applications/{application_id}",
        headers=auth_headers
    )

    assert owner_response.status_code == 200
    assert owner_response.json()["status"] == "Applied"


def test_user_cannot_delete_other_users_application(
    client,
    auth_headers,
    created_application
):
    second_headers = get_second_user_headers(client)

    application_id = created_application["id"]

    response = client.delete(
        f"/applications/{application_id}",
        headers=second_headers
    )

    assert response.status_code == 404

    owner_response = client.get(
        f"/applications/{application_id}",
        headers=auth_headers
    )

    assert owner_response.status_code == 200
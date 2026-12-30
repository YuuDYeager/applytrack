from tests.test_applications import get_second_user_headers


# ==========================================
# EMPTY DASHBOARD TEST
# ==========================================

def test_empty_dashboard(client, auth_headers):

    response = client.get(
        "/dashboard",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 0
    assert data["applied"] == 0
    assert data["shortlisted"] == 0
    assert data["interview"] == 0
    assert data["offer"] == 0
    assert data["rejected"] == 0
    assert data["withdrawn"] == 0
    assert data["success_rate"] == 0


# ==========================================
# SINGLE APPLICATION DASHBOARD
# ==========================================

def test_dashboard_single_application(
    client,
    auth_headers,
    created_application
):

    response = client.get(
        "/dashboard",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["applied"] == 1
    assert data["offer"] == 0
    assert data["success_rate"] == 0


# ==========================================
# MULTIPLE APPLICATION STATUSES
# ==========================================

def test_dashboard_status_counts(
    client,
    auth_headers,
    sample_application
):

    statuses = [
        "Applied",
        "Applied",
        "Shortlisted",
        "Interview",
        "Offer",
        "Rejected",
        "Withdrawn"
    ]

    for index, status in enumerate(statuses):

        payload = {
            **sample_application,
            "company_name": f"Company {index}",
            "status": status
        }

        response = client.post(
            "/applications",
            json=payload,
            headers=auth_headers
        )

        assert response.status_code in (200, 201)

    response = client.get(
        "/dashboard",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 7
    assert data["applied"] == 2
    assert data["shortlisted"] == 1
    assert data["interview"] == 1
    assert data["offer"] == 1
    assert data["rejected"] == 1
    assert data["withdrawn"] == 1


# ==========================================
# DASHBOARD AFTER STATUS UPDATE
# ==========================================

def test_dashboard_after_status_update(
    client,
    auth_headers,
    sample_application,
    created_application
):

    application_id = created_application["id"]

    payload = {
        **sample_application,
        "status": "Interview"
    }

    update_response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert update_response.status_code == 200

    response = client.get(
        "/dashboard",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["applied"] == 0
    assert data["interview"] == 1


# ==========================================
# DASHBOARD AFTER APPLICATION DELETION
# ==========================================

def test_dashboard_after_deletion(
    client,
    auth_headers,
    created_application
):

    application_id = created_application["id"]

    delete_response = client.delete(
        f"/applications/{application_id}",
        headers=auth_headers
    )

    assert delete_response.status_code == 204

    response = client.get(
        "/dashboard",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 0
    assert data["applied"] == 0
    assert data["success_rate"] == 0


# ==========================================
# SUCCESS RATE CALCULATION
# ==========================================

def test_dashboard_success_rate(
    client,
    auth_headers,
    sample_application
):

    statuses = [
        "Applied",
        "Applied",
        "Offer",
        "Offer"
    ]

    for index, status in enumerate(statuses):

        payload = {
            **sample_application,
            "company_name": f"Company {index}",
            "status": status
        }

        response = client.post(
            "/applications",
            json=payload,
            headers=auth_headers
        )

        assert response.status_code in (200, 201)

    response = client.get(
        "/dashboard",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 4
    assert data["offer"] == 2
    assert data["success_rate"] == 50.0


# ==========================================
# DASHBOARD USER DATA ISOLATION
# ==========================================

def test_dashboard_user_isolation(
    client,
    auth_headers,
    created_application
):

    second_headers = get_second_user_headers(client)

    second_response = client.get(
        "/dashboard",
        headers=second_headers
    )

    assert second_response.status_code == 200

    second_data = second_response.json()

    assert second_data["total"] == 0
    assert second_data["applied"] == 0

    owner_response = client.get(
        "/dashboard",
        headers=auth_headers
    )

    assert owner_response.status_code == 200

    owner_data = owner_response.json()

    assert owner_data["total"] == 1
    assert owner_data["applied"] == 1


# ==========================================
# UNAUTHORIZED DASHBOARD ACCESS
# ==========================================

def test_dashboard_without_authentication(client):

    response = client.get("/dashboard")

    assert response.status_code == 401
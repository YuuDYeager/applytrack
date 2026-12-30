from datetime import datetime, timedelta, timezone

from tests.test_applications import get_second_user_headers


# ==========================================
# EMPTY ACTIVITY TIMELINE
# ==========================================

def test_empty_activities(client, auth_headers):

    response = client.get(
        "/activities",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []


# ==========================================
# APPLICATION CREATION ACTIVITY
# ==========================================

def test_application_created_activity(
    client,
    auth_headers,
    created_application
):

    response = client.get(
        "/activities",
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1

    activity = activities[0]

    assert activity["action"] == "CREATED"
    assert activity["company_name"] == "Google"
    assert activity["job_title"] == "Data Analyst"
    assert activity["new_status"] == "Applied"
    assert activity["application_id"] == created_application["id"]


# ==========================================
# STATUS CHANGE ACTIVITY
# ==========================================

def test_status_changed_activity(
    client,
    auth_headers,
    sample_application,
    created_application
):

    payload = {
        **sample_application,
        "status": "Shortlisted"
    }

    response = client.put(
        f"/applications/{created_application['id']}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/activities",
        params={"action": "STATUS_CHANGED"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1
    assert activities[0]["action"] == "STATUS_CHANGED"
    assert activities[0]["old_status"] == "Applied"
    assert activities[0]["new_status"] == "Shortlisted"


# ==========================================
# APPLICATION UPDATE ACTIVITY
# ==========================================

def test_application_updated_activity(
    client,
    auth_headers,
    sample_application,
    created_application
):

    payload = {
        **sample_application,
        "salary": "12 LPA"
    }

    response = client.put(
        f"/applications/{created_application['id']}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/activities",
        params={"action": "UPDATED"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1
    assert activities[0]["action"] == "UPDATED"


# ==========================================
# INTERVIEW SCHEDULED ACTIVITY
# ==========================================

def test_interview_scheduled_activity(
    client,
    auth_headers,
    sample_application,
    created_application
):

    interview_date = (
        datetime.now(timezone.utc) + timedelta(days=7)
    ).isoformat()

    payload = {
        **sample_application,
        "status": "Interview",
        "interview_date": interview_date
    }

    response = client.put(
        f"/applications/{created_application['id']}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/activities",
        params={"action": "INTERVIEW_SCHEDULED"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1
    assert activities[0]["action"] == "INTERVIEW_SCHEDULED"


# ==========================================
# INTERVIEW RESCHEDULED ACTIVITY
# ==========================================

def test_interview_rescheduled_activity(
    client,
    auth_headers,
    sample_application,
    created_application
):

    application_id = created_application["id"]

    first_date = (
        datetime.now(timezone.utc) + timedelta(days=7)
    ).isoformat()

    second_date = (
        datetime.now(timezone.utc) + timedelta(days=10)
    ).isoformat()

    payload = {
        **sample_application,
        "status": "Interview",
        "interview_date": first_date
    }

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    payload["interview_date"] = second_date

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/activities",
        params={"action": "INTERVIEW_RESCHEDULED"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1
    assert activities[0]["action"] == "INTERVIEW_RESCHEDULED"


# ==========================================
# INTERVIEW CANCELLED ACTIVITY
# ==========================================

def test_interview_cancelled_activity(
    client,
    auth_headers,
    sample_application,
    created_application
):

    application_id = created_application["id"]

    interview_date = (
        datetime.now(timezone.utc) + timedelta(days=7)
    ).isoformat()

    payload = {
        **sample_application,
        "status": "Interview",
        "interview_date": interview_date
    }

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    payload["interview_date"] = None

    response = client.put(
        f"/applications/{application_id}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/activities",
        params={"action": "INTERVIEW_CANCELLED"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1
    assert activities[0]["action"] == "INTERVIEW_CANCELLED"


# ==========================================
# DELETED APPLICATION ACTIVITY
# ==========================================

def test_application_deleted_activity(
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

    response = client.get(
        "/activities",
        params={"action": "DELETED"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1
    assert activities[0]["action"] == "DELETED"
    assert activities[0]["company_name"] == "Google"
    assert activities[0]["application_id"] is None


# ==========================================
# HISTORY PERSISTENCE AFTER DELETION
# ==========================================

def test_activity_history_survives_deletion(
    client,
    auth_headers,
    created_application
):

    response = client.delete(
        f"/applications/{created_application['id']}",
        headers=auth_headers
    )

    assert response.status_code == 204

    response = client.get(
        "/activities",
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    actions = [
        activity["action"]
        for activity in activities
    ]

    assert len(activities) == 2
    assert "CREATED" in actions
    assert "DELETED" in actions

    assert all(
        activity["application_id"] is None
        for activity in activities
    )


# ==========================================
# NO DUPLICATE ACTIVITY ON UNCHANGED UPDATE
# ==========================================

def test_unchanged_application_no_extra_activity(
    client,
    auth_headers,
    sample_application,
    created_application
):

    response = client.put(
        f"/applications/{created_application['id']}",
        json=sample_application,
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/activities",
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1
    assert activities[0]["action"] == "CREATED"


# ==========================================
# ACTIVITY FILTERING
# ==========================================

def test_activity_filtering(
    client,
    auth_headers,
    sample_application,
    created_application
):

    payload = {
        **sample_application,
        "status": "Offer"
    }

    response = client.put(
        f"/applications/{created_application['id']}",
        json=payload,
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/activities",
        params={"action": "STATUS_CHANGED"},
        headers=auth_headers
    )

    assert response.status_code == 200

    activities = response.json()

    assert len(activities) == 1

    assert all(
        activity["action"] == "STATUS_CHANGED"
        for activity in activities
    )


# ==========================================
# ACTIVITY PAGINATION
# ==========================================

def test_activity_pagination(
    client,
    auth_headers,
    sample_application
):

    for index in range(5):

        payload = {
            **sample_application,
            "company_name": f"Company {index}"
        }

        response = client.post(
            "/applications",
            json=payload,
            headers=auth_headers
        )

        assert response.status_code in (200, 201)

    first_response = client.get(
        "/activities",
        params={"limit": 2, "offset": 0},
        headers=auth_headers
    )

    second_response = client.get(
        "/activities",
        params={"limit": 2, "offset": 2},
        headers=auth_headers
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_page = first_response.json()
    second_page = second_response.json()

    assert len(first_page) == 2
    assert len(second_page) == 2

    first_ids = {
        activity["id"]
        for activity in first_page
    }

    second_ids = {
        activity["id"]
        for activity in second_page
    }

    assert first_ids.isdisjoint(second_ids)

    assert first_page[0]["company_name"] == "Company 4"
    assert second_page[0]["company_name"] == "Company 2"


# ==========================================
# INVALID PAGINATION PARAMETERS
# ==========================================

def test_invalid_activity_limit(
    client,
    auth_headers
):

    response = client.get(
        "/activities",
        params={"limit": 101},
        headers=auth_headers
    )

    assert response.status_code == 422


# ==========================================
# ACTIVITY USER ISOLATION
# ==========================================

def test_activity_user_isolation(
    client,
    auth_headers,
    created_application
):

    second_headers = get_second_user_headers(client)

    response = client.get(
        "/activities",
        headers=second_headers
    )

    assert response.status_code == 200
    assert response.json() == []

    owner_response = client.get(
        "/activities",
        headers=auth_headers
    )

    assert owner_response.status_code == 200
    assert len(owner_response.json()) == 1


# ==========================================
# UNAUTHORIZED ACTIVITY ACCESS
# ==========================================

def test_activities_without_authentication(client):

    response = client.get("/activities")

    assert response.status_code == 401
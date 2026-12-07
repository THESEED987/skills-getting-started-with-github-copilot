from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


ACTIVITY = "Chess Club"
INITIAL_PARTICIPANT = "student1@example.com"


@pytest.fixture
def isolated_activities(monkeypatch):
    activities = deepcopy(app_module.activities)
    for index, activity in enumerate(activities.values(), start=1):
        activity["participants"] = [f"student{index}@example.com"]

    monkeypatch.setattr(app_module, "activities", activities)
    return activities


@pytest.fixture
def client(isolated_activities):
    return TestClient(app_module.app)


def test_list_activities_returns_six_sample_activities(client):
    response = client.get("/activities")

    assert response.status_code == 200
    activities = response.json()
    assert len(activities) == 6
    assert {"Chess Club", "Programming Class", "Gym Class", "Debate Club", "Robotics Team", "Gardening Club"} == set(
        activities
    )
    assert all(
        participant.endswith("@example.com")
        for activity in activities.values()
        for participant in activity["participants"]
    )


def test_signup_adds_a_new_participant(client):
    email = "newstudent@example.com"

    response = client.post(
        f"/activities/{ACTIVITY}/signup",
        params={"email": email},
    )

    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {ACTIVITY}"}
    assert email in client.get("/activities").json()[ACTIVITY]["participants"]


def test_signup_rejects_a_duplicate_participant(client):
    response = client.post(
        f"/activities/{ACTIVITY}/signup",
        params={"email": INITIAL_PARTICIPANT},
    )

    assert response.status_code == 400
    assert INITIAL_PARTICIPANT in client.get("/activities").json()[ACTIVITY]["participants"]


def test_unregister_removes_a_participant_and_rejects_repeat_or_missing(client):
    response = client.delete(
        f"/activities/{ACTIVITY}/signup",
        params={"email": INITIAL_PARTICIPANT},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {INITIAL_PARTICIPANT} from {ACTIVITY}"
    }
    assert INITIAL_PARTICIPANT not in client.get("/activities").json()[ACTIVITY]["participants"]

    repeated = client.delete(
        f"/activities/{ACTIVITY}/signup",
        params={"email": INITIAL_PARTICIPANT},
    )
    missing = client.delete(
        f"/activities/{ACTIVITY}/signup",
        params={"email": "absentstudent@example.com"},
    )

    assert repeated.status_code == 404
    assert missing.status_code == 404

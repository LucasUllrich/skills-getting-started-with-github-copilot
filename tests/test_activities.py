import pytest
from fastapi.testclient import TestClient


class TestGetActivities:
    """Test suite for GET /activities endpoint."""

    def test_get_activities_returns_all_activities(self, client: TestClient):
        """Test that GET /activities returns all activities."""
        response = client.get("/activities")
        assert response.status_code == 200
        activities_data = response.json()
        assert isinstance(activities_data, dict)
        assert len(activities_data) == 9
        assert "Chess Club" in activities_data
        assert "Programming Class" in activities_data

    def test_get_activities_returns_correct_structure(self, client: TestClient):
        """Test that activities have the correct data structure."""
        response = client.get("/activities")
        activities_data = response.json()
        chess_club = activities_data["Chess Club"]

        assert "description" in chess_club
        assert "schedule" in chess_club
        assert "max_participants" in chess_club
        assert "participants" in chess_club
        assert isinstance(chess_club["participants"], list)

    def test_get_activities_includes_participants(self, client: TestClient):
        """Test that activities include initial participants."""
        response = client.get("/activities")
        activities_data = response.json()
        chess_club = activities_data["Chess Club"]

        assert len(chess_club["participants"]) == 2
        assert "michael@mergington.edu" in chess_club["participants"]
        assert "daniel@mergington.edu" in chess_club["participants"]

    def test_get_activities_empty_participant_lists(self, client: TestClient):
        """Test that some activities have empty participant lists."""
        response = client.get("/activities")
        activities_data = response.json()
        soccer_team = activities_data["Soccer Team"]

        assert len(soccer_team["participants"]) == 0


class TestSignupForActivity:
    """Test suite for POST /activities/{activity_name}/signup endpoint."""

    def test_signup_success(self, client: TestClient):
        """Test successful signup for an activity."""
        response = client.post(
            "/activities/Soccer Team/signup?email=alice@mergington.edu"
        )
        assert response.status_code == 200
        result = response.json()
        assert "message" in result
        assert "alice@mergington.edu" in result["message"]
        assert "Soccer Team" in result["message"]

    def test_signup_adds_participant(self, client: TestClient):
        """Test that signup adds the participant to the activity."""
        # Signup
        client.post("/activities/Soccer Team/signup?email=bob@mergington.edu")

        # Verify participant was added
        response = client.get("/activities")
        activities_data = response.json()
        assert "bob@mergington.edu" in activities_data["Soccer Team"]["participants"]

    def test_signup_multiple_participants(self, client: TestClient):
        """Test that multiple participants can sign up for the same activity."""
        client.post("/activities/Soccer Team/signup?email=alice@mergington.edu")
        client.post("/activities/Soccer Team/signup?email=bob@mergington.edu")

        response = client.get("/activities")
        activities_data = response.json()
        assert len(activities_data["Soccer Team"]["participants"]) == 2
        assert "alice@mergington.edu" in activities_data["Soccer Team"]["participants"]
        assert "bob@mergington.edu" in activities_data["Soccer Team"]["participants"]

    def test_signup_duplicate_email_fails(self, client: TestClient):
        """Test that duplicate signup for the same participant fails."""
        response1 = client.post(
            "/activities/Chess Club/signup?email=test@mergington.edu"
        )
        assert response1.status_code == 200

        # Try to signup again with the same email
        response2 = client.post(
            "/activities/Chess Club/signup?email=test@mergington.edu"
        )
        assert response2.status_code == 400
        result = response2.json()
        assert "already signed up" in result["detail"]

    def test_signup_activity_not_found(self, client: TestClient):
        """Test that signup fails for non-existent activity."""
        response = client.post(
            "/activities/Nonexistent Activity/signup?email=test@mergington.edu"
        )
        assert response.status_code == 404
        result = response.json()
        assert "not found" in result["detail"]

    def test_signup_multiple_activities_same_user(self, client: TestClient):
        """Test that a user can sign up for multiple different activities."""
        client.post("/activities/Soccer Team/signup?email=charlie@mergington.edu")
        client.post("/activities/Swimming Club/signup?email=charlie@mergington.edu")

        response = client.get("/activities")
        activities_data = response.json()
        assert "charlie@mergington.edu" in activities_data["Soccer Team"]["participants"]
        assert "charlie@mergington.edu" in activities_data["Swimming Club"]["participants"]


class TestRemoveParticipant:
    """Test suite for DELETE /activities/{activity_name}/participants endpoint."""

    def test_remove_participant_success(self, client: TestClient):
        """Test successful removal of a participant."""
        # First add a participant
        client.post("/activities/Soccer Team/signup?email=david@mergington.edu")

        # Then remove them
        response = client.delete(
            "/activities/Soccer Team/participants?email=david@mergington.edu"
        )
        assert response.status_code == 200
        result = response.json()
        assert "message" in result
        assert "david@mergington.edu" in result["message"]

    def test_remove_participant_actually_removes(self, client: TestClient):
        """Test that remove actually removes participant from the list."""
        # Add a participant
        client.post("/activities/Soccer Team/signup?email=eve@mergington.edu")

        # Verify they're there
        response = client.get("/activities")
        activities_data = response.json()
        assert "eve@mergington.edu" in activities_data["Soccer Team"]["participants"]

        # Remove them
        client.delete("/activities/Soccer Team/participants?email=eve@mergington.edu")

        # Verify they're gone
        response = client.get("/activities")
        activities_data = response.json()
        assert "eve@mergington.edu" not in activities_data["Soccer Team"]["participants"]

    def test_remove_existing_participant(self, client: TestClient):
        """Test removal of an already registered participant."""
        response = client.delete(
            "/activities/Chess Club/participants?email=michael@mergington.edu"
        )
        assert response.status_code == 200

        # Verify removal
        response = client.get("/activities")
        activities_data = response.json()
        assert "michael@mergington.edu" not in activities_data["Chess Club"]["participants"]

    def test_remove_participant_not_found(self, client: TestClient):
        """Test that removing non-existent participant fails."""
        response = client.delete(
            "/activities/Soccer Team/participants?email=nonexistent@mergington.edu"
        )
        assert response.status_code == 404
        result = response.json()
        assert "not found" in result["detail"]

    def test_remove_participant_activity_not_found(self, client: TestClient):
        """Test that removal fails for non-existent activity."""
        response = client.delete(
            "/activities/Nonexistent Activity/participants?email=test@mergington.edu"
        )
        assert response.status_code == 404
        result = response.json()
        assert "not found" in result["detail"]


class TestIntegrationWorkflows:
    """Integration tests for complete workflows."""

    def test_signup_and_remove_workflow(self, client: TestClient):
        """Test complete workflow: signup user, verify in list, remove, verify removed."""
        email = "frank@mergington.edu"
        activity = "Programming Class"

        # Step 1: Signup
        response = client.post(f"/activities/{activity}/signup?email={email}")
        assert response.status_code == 200

        # Step 2: Verify in list
        response = client.get("/activities")
        activities_data = response.json()
        assert email in activities_data[activity]["participants"]

        # Step 3: Remove
        response = client.delete(f"/activities/{activity}/participants?email={email}")
        assert response.status_code == 200

        # Step 4: Verify removed
        response = client.get("/activities")
        activities_data = response.json()
        assert email not in activities_data[activity]["participants"]

    def test_signup_conflicts_with_existing_participant(self, client: TestClient):
        """Test that signup conflicts can't be bypassed."""
        email = "michael@mergington.edu"  # Already in Chess Club

        response = client.post(f"/activities/Chess Club/signup?email={email}")
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"]

    def test_multiple_operations_sequence(self, client: TestClient):
        """Test a sequence of multiple operations on various activities."""
        # Add users to different activities
        client.post("/activities/Art Club/signup?email=user1@mergington.edu")
        client.post("/activities/Art Club/signup?email=user2@mergington.edu")
        client.post("/activities/Drama Club/signup?email=user1@mergington.edu")

        # Verify
        response = client.get("/activities")
        activities_data = response.json()
        assert len(activities_data["Art Club"]["participants"]) == 2
        assert len(activities_data["Drama Club"]["participants"]) == 1

        # Remove one
        client.delete("/activities/Art Club/participants?email=user1@mergington.edu")

        # Verify
        response = client.get("/activities")
        activities_data = response.json()
        assert len(activities_data["Art Club"]["participants"]) == 1
        assert "user2@mergington.edu" in activities_data["Art Club"]["participants"]
        assert len(activities_data["Drama Club"]["participants"]) == 1  # Unchanged

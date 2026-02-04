"""Tests for the Habit Tracker API."""

import pytest
from fastapi.testclient import TestClient
from datetime import date, timedelta
import os
import tempfile
import sqlite3


@pytest.fixture
def client():
    """Create a test client with a fresh database."""
    # Use a temporary file for the test database
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    os.environ["DATABASE_PATH"] = db_path

    # Initialize database tables directly
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    # Clear tables if they exist (for test isolation)
    cursor.execute("DROP TABLE IF EXISTS checkins")
    cursor.execute("DROP TABLE IF EXISTS habits")
    cursor.execute("""
        CREATE TABLE habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            frequency TEXT NOT NULL DEFAULT 'daily',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            archived BOOLEAN DEFAULT FALSE
        )
    """)
    cursor.execute("""
        CREATE TABLE checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            date DATE NOT NULL,
            completed BOOLEAN DEFAULT TRUE,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (habit_id) REFERENCES habits(id),
            UNIQUE(habit_id, date)
        )
    """)
    conn.commit()
    conn.close()

    # Import app after setting env var
    from app.main import app

    with TestClient(app) as client:
        yield client

    # Cleanup
    try:
        os.unlink(db_path)
    except OSError:
        pass


class TestHealthCheck:
    """Tests for health check endpoint."""

    def test_healthz(self, client):
        """Test health check returns ok."""
        response = client.get("/healthz")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestHabits:
    """Tests for habit CRUD operations."""

    def test_create_habit(self, client):
        """Test creating a new habit."""
        response = client.post(
            "/habits",
            json={
                "name": "Exercise",
                "description": "Daily workout",
                "frequency": "daily",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Exercise"
        assert data["description"] == "Daily workout"
        assert data["frequency"] == "daily"
        assert not data["archived"]
        assert "id" in data

    def test_list_habits(self, client):
        """Test listing habits."""
        # Get initial count
        initial_response = client.get("/habits")
        initial_count = len(initial_response.json())

        # Create some habits
        client.post("/habits", json={"name": "Habit 1"})
        client.post("/habits", json={"name": "Habit 2"})

        response = client.get("/habits")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == initial_count + 2

    def test_get_habit(self, client):
        """Test getting a specific habit."""
        # Create a habit
        create_response = client.post("/habits", json={"name": "Test Habit"})
        habit_id = create_response.json()["id"]

        response = client.get(f"/habits/{habit_id}")
        assert response.status_code == 200
        assert response.json()["name"] == "Test Habit"

    def test_get_habit_not_found(self, client):
        """Test getting a non-existent habit."""
        response = client.get("/habits/999")
        assert response.status_code == 404

    def test_update_habit(self, client):
        """Test updating a habit."""
        # Create a habit
        create_response = client.post("/habits", json={"name": "Original"})
        habit_id = create_response.json()["id"]

        # Update it
        response = client.put(f"/habits/{habit_id}", json={"name": "Updated"})
        assert response.status_code == 200
        assert response.json()["name"] == "Updated"

    def test_delete_habit(self, client):
        """Test deleting a habit."""
        # Create a habit
        create_response = client.post("/habits", json={"name": "To Delete"})
        habit_id = create_response.json()["id"]

        # Delete it
        response = client.delete(f"/habits/{habit_id}")
        assert response.status_code == 200

        # Verify it's gone
        get_response = client.get(f"/habits/{habit_id}")
        assert get_response.status_code == 404

    def test_archive_habit(self, client):
        """Test archiving a habit."""
        # Get initial counts
        initial_active = len(client.get("/habits").json())
        initial_all = len(client.get("/habits?include_archived=true").json())

        # Create a habit
        create_response = client.post("/habits", json={"name": "To Archive"})
        habit_id = create_response.json()["id"]

        # Archive it
        response = client.put(f"/habits/{habit_id}", json={"archived": True})
        assert response.status_code == 200
        assert response.json()["archived"] is True

        # Verify active count is same as before (archived habit not counted)
        list_response = client.get("/habits")
        assert len(list_response.json()) == initial_active

        # But total count increased by 1
        archived_response = client.get("/habits?include_archived=true")
        assert len(archived_response.json()) == initial_all + 1


class TestCheckins:
    """Tests for checkin operations."""

    def test_create_checkin(self, client):
        """Test creating a checkin."""
        # Create a habit first
        habit_response = client.post("/habits", json={"name": "Test Habit"})
        habit_id = habit_response.json()["id"]

        # Create a checkin
        today = date.today().isoformat()
        response = client.post(
            "/checkins",
            json={
                "habit_id": habit_id,
                "date": today,
                "completed": True,
                "notes": "Did it!",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["habit_id"] == habit_id
        assert data["completed"] is True
        assert data["notes"] == "Did it!"

    def test_list_checkins(self, client):
        """Test listing checkins."""
        # Get initial count
        initial_count = len(client.get("/checkins").json())

        # Create a habit and some checkins
        habit_response = client.post("/habits", json={"name": "Test Habit"})
        habit_id = habit_response.json()["id"]

        today = date.today()
        for i in range(3):
            checkin_date = (today - timedelta(days=i)).isoformat()
            client.post("/checkins", json={"habit_id": habit_id, "date": checkin_date})

        response = client.get("/checkins")
        assert response.status_code == 200
        assert len(response.json()) == initial_count + 3

    def test_list_checkins_by_habit(self, client):
        """Test filtering checkins by habit."""
        # Create two habits
        habit1 = client.post("/habits", json={"name": "Habit 1"}).json()
        habit2 = client.post("/habits", json={"name": "Habit 2"}).json()

        today = date.today().isoformat()
        client.post("/checkins", json={"habit_id": habit1["id"], "date": today})
        client.post("/checkins", json={"habit_id": habit2["id"], "date": today})

        response = client.get(f"/checkins?habit_id={habit1['id']}")
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["habit_id"] == habit1["id"]

    def test_delete_checkin(self, client):
        """Test deleting a checkin."""
        # Get initial count
        initial_count = len(client.get("/checkins").json())

        # Create a habit and checkin
        habit_response = client.post("/habits", json={"name": "Test Habit"})
        habit_id = habit_response.json()["id"]

        checkin_response = client.post(
            "/checkins", json={"habit_id": habit_id, "date": date.today().isoformat()}
        )
        checkin_id = checkin_response.json()["id"]

        # Verify checkin was created
        assert len(client.get("/checkins").json()) == initial_count + 1

        # Delete it
        response = client.delete(f"/checkins/{checkin_id}")
        assert response.status_code == 200

        # Verify count is back to initial
        list_response = client.get("/checkins")
        assert len(list_response.json()) == initial_count


class TestStats:
    """Tests for statistics endpoints."""

    def test_habit_stats(self, client):
        """Test getting habit statistics."""
        # Create a habit
        habit_response = client.post("/habits", json={"name": "Test Habit"})
        habit_id = habit_response.json()["id"]

        # Add some checkins
        today = date.today()
        for i in range(5):
            checkin_date = (today - timedelta(days=i)).isoformat()
            client.post(
                "/checkins",
                json={
                    "habit_id": habit_id,
                    "date": checkin_date,
                    "completed": i < 4,  # 4 completed, 1 not
                },
            )

        response = client.get(f"/habits/{habit_id}/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["habit_id"] == habit_id
        assert data["total_checkins"] == 5
        assert data["completed_checkins"] == 4
        assert data["completion_rate"] == 80.0

    def test_streak_calculation(self, client):
        """Test streak calculation."""
        # Create a habit
        habit_response = client.post("/habits", json={"name": "Streak Test"})
        habit_id = habit_response.json()["id"]

        # Add consecutive checkins for the last 3 days
        today = date.today()
        for i in range(3):
            checkin_date = (today - timedelta(days=i)).isoformat()
            client.post(
                "/checkins",
                json={"habit_id": habit_id, "date": checkin_date, "completed": True},
            )

        response = client.get(f"/habits/{habit_id}/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["current_streak"] == 3
        assert data["longest_streak"] == 3

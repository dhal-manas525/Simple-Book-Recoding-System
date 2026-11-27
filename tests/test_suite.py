"""
Verification test suite for Book Recording System.
Tests configuration, blueprints, templates, models, and disconnection resilience.
"""
import pytest
from app import create_app
from config import Config
from database import get_connection_status
from models.book import BookModel
from models.student import StudentModel
from models.issue import IssueModel

@pytest.fixture
def app():
    app = create_app()
    app.config["TESTING"] = True
    return app

@pytest.fixture
def client(app):
    return app.test_client()

def test_config_masking():
    """Verify MongoDB URI masking protects sensitive credentials."""
    sample_uri = "mongodb+srv://adminUser:SuperSecret123@cluster0.abcde.mongodb.net/?retryWrites=true"
    Config.MONGODB_URI = sample_uri
    masked = Config.get_masked_uri()
    assert "SuperSecret123" not in masked
    assert "adminUser:****@" in masked

def test_routes_load_without_db(client):
    """Verify that all HTML routes render cleanly even when database is disconnected."""
    routes = [
        ("/", 200, b"Dashboard"),
        ("/books", 200, b"Book Inventory Management"),
        ("/students", 200, b"Student Membership Management"),
        ("/issue", 200, b"Issue Book to Student"),
        ("/return", 200, b"Book Return Processing Desk"),
        ("/history", 200, b"Circulation & Issue History"),
        ("/settings", 200, b"Database Status & Configuration"),
    ]

    for path, expected_status, content_substring in routes:
        response = client.get(path)
        assert response.status_code == expected_status, f"Route {path} failed with {response.status_code}"
        assert content_substring in response.data, f"Content '{content_substring.decode()}' missing from {path}"

def test_api_stats_endpoint(client):
    """Verify REST API stats returns JSON with required fields."""
    response = client.get("/api/dashboard/stats")
    assert response.status_code == 200
    data = response.get_json()
    assert "total_books" in data
    assert "total_copies" in data
    assert "available_copies" in data
    assert "issued_copies" in data
    assert "total_students" in data
    assert "overdue_books" in data
    assert "database_connected" in data

def test_validation_book_model():
    """Verify validation stops invalid book data."""
    # Empty title
    res1 = BookModel.create_book({"title": "", "author": "Silberschatz"})
    assert res1["success"] is False
    assert "title is required" in res1["message"]

    # Empty author
    res2 = BookModel.create_book({"title": "DBMS", "author": ""})
    assert res2["success"] is False
    assert "Author name is required" in res2["message"]

    # Negative or zero copies
    res3 = BookModel.create_book({"title": "DBMS", "author": "Silberschatz", "total_copies": 0})
    assert res3["success"] is False
    assert "at least 1" in res3["message"]

def test_validation_student_model():
    """Verify validation stops invalid student data."""
    # Empty name
    res1 = StudentModel.create_student({"student_name": "", "roll_no": "MCA01"})
    assert res1["success"] is False
    assert "Student name is required" in res1["message"]

    # Empty roll number
    res2 = StudentModel.create_student({"student_name": "Aarav", "roll_no": ""})
    assert res2["success"] is False
    assert "Roll number is required" in res2["message"]

def test_404_handler(client):
    """Verify 404 page handler."""
    response = client.get("/non-existent-route-path")
    assert response.status_code == 404
    assert b"Resource Not Found" in response.data

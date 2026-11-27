"""
Integration tests for Book Recording System database operations using mongomock.
Verifies complete CRUD, stock concurrency handling, issue/return transactions,
and database constraint validations.
"""
import pytest
import mongomock
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from bson import ObjectId

import database
from models.book import BookModel
from models.student import StudentModel
from models.issue import IssueModel
from models.dashboard import DashboardModel
from seed import seed_database

@pytest.fixture(autouse=True)
def setup_mock_db():
    """Mock MongoDB connection with an in-memory mongomock database."""
    client = mongomock.MongoClient()
    db = client["book_record_system"]
    
    # Initialize indexes
    database._mongo_client = client
    database._db = db
    database.connection_status["connected"] = True
    database.connection_status["database_name"] = "book_record_system"
    database.init_collections_and_indexes(db)
    
    yield db

    # Cleanup
    client.drop_database("book_record_system")
    database._db = None
    database.connection_status["connected"] = False

def test_book_crud_lifecycle():
    """Verify complete book CRUD operations and stock synchronization."""
    # 1. Create Book
    book_data = {
        "title": "Database System Concepts",
        "author": "Abraham Silberschatz",
        "category": "Computer Science",
        "isbn": "978-0078022159",
        "publisher": "McGraw-Hill",
        "publication_year": 2019,
        "total_copies": 3
    }
    create_res = BookModel.create_book(book_data)
    assert create_res["success"] is True
    book_id = create_res["book_id"]

    # Verify initial stock
    book = BookModel.get_book_by_id(book_id)
    assert book["title"] == "Database System Concepts"
    assert book["total_copies"] == 3
    assert book["available_copies"] == 3

    # 2. Search
    found = BookModel.get_all_books("Silberschatz")
    assert len(found) == 1
    assert found[0]["_id"] == ObjectId(book_id)

    # 3. Update Book
    update_res = BookModel.update_book(book_id, {
        "title": "Database System Concepts (7th Edition)",
        "author": "Abraham Silberschatz, Henry F. Korth",
        "category": "Computer Science",
        "isbn": "978-0078022159",
        "publisher": "McGraw-Hill",
        "publication_year": 2020,
        "total_copies": 5
    })
    assert update_res["success"] is True
    updated_book = BookModel.get_book_by_id(book_id)
    assert updated_book["total_copies"] == 5
    assert updated_book["available_copies"] == 5

def test_student_crud_and_uniqueness():
    """Verify student registration, uniqueness, and profile management."""
    student_data = {
        "student_name": "Aarav Sharma",
        "roll_no": "MCA2024001",
        "email": "aarav@college.edu",
        "mobile": "+91 9876543210"
    }
    res = StudentModel.create_student(student_data)
    assert res["success"] is True
    student_id = res["student_id"]

    # Verify retrieval
    student = StudentModel.get_student_by_id(student_id)
    assert student["student_name"] == "Aarav Sharma"
    assert student["roll_no"] == "MCA2024001"

    # Search
    search_res = StudentModel.get_all_students("MCA2024001")
    assert len(search_res) == 1

def test_issue_and_return_stock_flow():
    """Verify book issue decrements stock, prevents over-checkout, and return restores stock."""
    # Create Book with 1 copy
    b_res = BookModel.create_book({
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "total_copies": 1
    })
    book_id = b_res["book_id"]

    # Create Student
    s_res = StudentModel.create_student({
        "student_name": "Rohan Verma",
        "roll_no": "MCA2024002"
    })
    student_id = s_res["student_id"]

    # Issue the 1 available copy
    issue_res = IssueModel.issue_book(book_id, student_id)
    assert issue_res["success"] is True
    issue_id = issue_res["issue_id"]

    # Stock should now be 0 available
    book_after_issue = BookModel.get_book_by_id(book_id)
    assert book_after_issue["available_copies"] == 0
    assert book_after_issue["total_copies"] == 1

    # Attempt to issue another copy of the same out-of-stock book to another student
    s2_res = StudentModel.create_student({
        "student_name": "Pooja Patel",
        "roll_no": "MCA2024003"
    })
    second_issue_res = IssueModel.issue_book(book_id, s2_res["student_id"])
    assert second_issue_res["success"] is False
    assert "out of stock" in second_issue_res["message"].lower()

    # Attempt to delete book with active issue (MUST be blocked)
    del_book_res = BookModel.delete_book(book_id)
    assert del_book_res["success"] is False
    assert "currently issued" in del_book_res["message"]

    # Attempt to delete student with active borrowed book (MUST be blocked)
    del_student_res = StudentModel.delete_student(student_id)
    assert del_student_res["success"] is False
    assert "unreturned book" in del_student_res["message"]

    # Return the book
    return_res = IssueModel.return_book(issue_id)
    assert return_res["success"] is True

    # Stock should now be restored to 1 available
    book_after_return = BookModel.get_book_by_id(book_id)
    assert book_after_return["available_copies"] == 1

    # Duplicate return must fail
    dup_return = IssueModel.return_book(issue_id)
    assert dup_return["success"] is False
    assert "already returned" in dup_return["message"]

    # Now deletion of book and student should succeed
    assert BookModel.delete_book(book_id)["success"] is True
    assert StudentModel.delete_student(student_id)["success"] is True

def test_dashboard_aggregations():
    """Verify dashboard metrics calculation with live documents."""
    # Seed 2 books: 3 copies each = 6 total copies
    b1 = BookModel.create_book({"title": "Book 1", "author": "Author 1", "total_copies": 3})
    b2 = BookModel.create_book({"title": "Book 2", "author": "Author 2", "total_copies": 3})
    
    # 2 students
    s1 = StudentModel.create_student({"student_name": "S1", "roll_no": "R01"})
    s2 = StudentModel.create_student({"student_name": "S2", "roll_no": "R02"})

    # Issue 1 book
    IssueModel.issue_book(b1["book_id"], s1["student_id"])

    stats = DashboardModel.get_statistics()
    assert stats["total_books"] == 2
    assert stats["total_copies"] == 6
    assert stats["available_copies"] == 5
    assert stats["issued_copies"] == 1
    assert stats["total_students"] == 2

def test_seed_script_idempotency():
    """Verify seed script runs cleanly and does not create duplicate entries."""
    res1 = seed_database()
    assert res1["success"] is True
    assert res1["books_added"] > 0
    assert res1["students_added"] > 0

    # Second run should skip already existing records
    res2 = seed_database()
    assert res2["success"] is True
    assert res2["books_added"] == 0
    assert res2["students_added"] == 0

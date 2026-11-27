"""
Sample Data Seeding Script for Book Recording System.
Inserts realistic MCA textbooks and student profiles into MongoDB Atlas.
Idempotent: Does not insert duplicate records if run repeatedly.
"""
from datetime import datetime, timezone
from database import connect_to_database, get_collections
from config import Config

SAMPLE_BOOKS = [
    {
        "title": "Database System Concepts",
        "author": "Abraham Silberschatz, Henry F. Korth",
        "category": "Database Management",
        "isbn": "978-0078022159",
        "publisher": "McGraw-Hill Education",
        "publication_year": 2019,
        "total_copies": 5,
        "available_copies": 5
    },
    {
        "title": "Introduction to Algorithms",
        "author": "Thomas H. Cormen, Charles E. Leiserson",
        "category": "Data Structures & Algorithms",
        "isbn": "978-0262033848",
        "publisher": "MIT Press",
        "publication_year": 2022,
        "total_copies": 4,
        "available_copies": 4
    },
    {
        "title": "Operating System Concepts",
        "author": "Abraham Silberschatz, Peter B. Galvin",
        "category": "Operating Systems",
        "isbn": "978-1119800361",
        "publisher": "John Wiley & Sons",
        "publication_year": 2021,
        "total_copies": 6,
        "available_copies": 6
    },
    {
        "title": "Computer Networks: A Systems Approach",
        "author": "Larry L. Peterson, Bruce S. Davie",
        "category": "Computer Networks",
        "isbn": "978-0128182000",
        "publisher": "Morgan Kaufmann",
        "publication_year": 2021,
        "total_copies": 4,
        "available_copies": 4
    },
    {
        "title": "Clean Code: A Handbook of Agile Software Craftsmanship",
        "author": "Robert C. Martin",
        "category": "Software Engineering",
        "isbn": "978-0132350884",
        "publisher": "Prentice Hall",
        "publication_year": 2008,
        "total_copies": 3,
        "available_copies": 3
    },
    {
        "title": "Artificial Intelligence: A Modern Approach",
        "author": "Stuart Russell, Peter Norvig",
        "category": "Artificial Intelligence",
        "isbn": "978-0134610993",
        "publisher": "Pearson",
        "publication_year": 2020,
        "total_copies": 4,
        "available_copies": 4
    },
    {
        "title": "Python Crash Course: A Hands-On Project-Based Introduction",
        "author": "Eric Matthes",
        "category": "Programming Languages",
        "isbn": "978-1593279288",
        "publisher": "No Starch Press",
        "publication_year": 2023,
        "total_copies": 5,
        "available_copies": 5
    },
    {
        "title": "Software Engineering: A Practitioner's Approach",
        "author": "Roger S. Pressman, Bruce R. Maxim",
        "category": "Software Engineering",
        "isbn": "978-0078022128",
        "publisher": "McGraw-Hill Education",
        "publication_year": 2020,
        "total_copies": 5,
        "available_copies": 5
    }
]

SAMPLE_STUDENTS = [
    {
        "student_name": "Aarav Sharma",
        "roll_no": "MCA2024001",
        "mobile": "+91 98765 43210",
        "email": "aarav.sharma@college.edu"
    },
    {
        "student_name": "Ananya Iyer",
        "roll_no": "MCA2024002",
        "mobile": "+91 98765 43211",
        "email": "ananya.iyer@college.edu"
    },
    {
        "student_name": "Rohan Verma",
        "roll_no": "MCA2024003",
        "mobile": "+91 98765 43212",
        "email": "rohan.verma@college.edu"
    },
    {
        "student_name": "Pooja Patel",
        "roll_no": "MCA2024004",
        "mobile": "+91 98765 43213",
        "email": "pooja.patel@college.edu"
    },
    {
        "student_name": "Karthik Nair",
        "roll_no": "MCA2024005",
        "mobile": "+91 98765 43214",
        "email": "karthik.nair@college.edu"
    }
]


def seed_database():
    """
    Inserts sample books and students into MongoDB Atlas.
    Skips any records that already exist.
    """
    cols = get_collections()
    if cols is None:
        db = connect_to_database()
        if db is None:
            return {
                "success": False,
                "message": "Cannot seed data: MongoDB Atlas is not connected. Please verify .env configuration."
            }
        cols = get_collections()
    books_col = cols["books"]
    students_col = cols["students"]

    books_added = 0
    books_skipped = 0
    students_added = 0
    students_skipped = 0

    now = datetime.now(timezone.utc)

    # 1. Seed Books
    for b in SAMPLE_BOOKS:
        # Check by ISBN or title
        existing = books_col.find_one({"$or": [{"isbn": b["isbn"]}, {"title": b["title"]}]})
        if existing:
            books_skipped += 1
        else:
            doc = dict(b)
            doc["created_at"] = now
            books_col.insert_one(doc)
            books_added += 1

    # 2. Seed Students
    for s in SAMPLE_STUDENTS:
        existing = students_col.find_one({"roll_no": s["roll_no"]})
        if existing:
            students_skipped += 1
        else:
            doc = dict(s)
            doc["created_at"] = now
            students_col.insert_one(doc)
            students_added += 1

    msg = (
        f"Seeding Complete! Added {books_added} books ({books_skipped} skipped), "
        f"and {students_added} students ({students_skipped} skipped)."
    )
    print(f"\n[+] {msg}\n")
    return {
        "success": True,
        "message": msg,
        "books_added": books_added,
        "students_added": students_added
    }


if __name__ == "__main__":
    print("\n--- Running Book Recording System Seed Script ---")
    seed_database()

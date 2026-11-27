"""
Student Model and Data Operations.
"""
from datetime import datetime, timezone
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from database import get_collections

class StudentModel:
    """Handles CRUD operations and business logic for Students."""

    @staticmethod
    def create_student(data: dict) -> dict:
        """
        Validate and insert a new student.
        Enforces unique roll_no.
        """
        name = data.get("student_name", "").strip()
        roll_no = data.get("roll_no", "").strip().upper()
        mobile = data.get("mobile", "").strip()
        email = data.get("email", "").strip()

        if not name:
            return {"success": False, "message": "Student name is required."}
        if not roll_no:
            return {"success": False, "message": "Roll number is required."}

        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected."}

        student_doc = {
            "student_name": name,
            "roll_no": roll_no,
            "mobile": mobile,
            "email": email,
            "created_at": datetime.now(timezone.utc)
        }

        try:
            res = cols["students"].insert_one(student_doc)
            return {
                "success": True,
                "message": f"Student '{name}' ({roll_no}) registered successfully!",
                "student_id": str(res.inserted_id)
            }
        except DuplicateKeyError:
            return {
                "success": False,
                "message": f"A student with Roll Number '{roll_no}' already exists."
            }
        except Exception as e:
            return {"success": False, "message": f"Error registering student: {str(e)}"}

    @staticmethod
    def get_all_students(search_query: str = None) -> list:
        """Fetch all students with optional search filtering by name or roll number."""
        cols = get_collections()
        if not cols:
            return []

        query = {}
        if search_query and search_query.strip():
            sq = search_query.strip()
            query = {
                "$or": [
                    {"student_name": {"$regex": sq, "$options": "i"}},
                    {"roll_no": {"$regex": sq, "$options": "i"}},
                    {"email": {"$regex": sq, "$options": "i"}},
                    {"mobile": {"$regex": sq, "$options": "i"}}
                ]
            }

        cursor = cols["students"].find(query).sort("roll_no", 1)
        return list(cursor)

    @staticmethod
    def get_student_by_id(student_id: str) -> dict | None:
        """Fetch single student by ID."""
        cols = get_collections()
        if not cols:
            return None

        if not ObjectId.is_valid(student_id):
            return None

        return cols["students"].find_one({"_id": ObjectId(student_id)})

    @staticmethod
    def update_student(student_id: str, data: dict) -> dict:
        """Update existing student details."""
        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected."}

        if not ObjectId.is_valid(student_id):
            return {"success": False, "message": "Invalid student ID."}

        oid = ObjectId(student_id)
        existing = cols["students"].find_one({"_id": oid})
        if not existing:
            return {"success": False, "message": "Student not found."}

        name = data.get("student_name", "").strip()
        roll_no = data.get("roll_no", "").strip().upper()
        mobile = data.get("mobile", "").strip()
        email = data.get("email", "").strip()

        if not name:
            return {"success": False, "message": "Student name cannot be empty."}
        if not roll_no:
            return {"success": False, "message": "Roll number cannot be empty."}

        update_doc = {
            "$set": {
                "student_name": name,
                "roll_no": roll_no,
                "mobile": mobile,
                "email": email,
                "updated_at": datetime.now(timezone.utc)
            }
        }

        try:
            cols["students"].update_one({"_id": oid}, update_doc)
            return {"success": True, "message": f"Student '{name}' updated successfully."}
        except DuplicateKeyError:
            return {
                "success": False,
                "message": f"Roll number '{roll_no}' is already used by another student."
            }
        except Exception as e:
            return {"success": False, "message": f"Error updating student: {str(e)}"}

    @staticmethod
    def delete_student(student_id: str) -> dict:
        """
        Delete a student document.
        Prevent deletion if the student currently has active borrowed books.
        """
        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected."}

        if not ObjectId.is_valid(student_id):
            return {"success": False, "message": "Invalid student ID."}

        oid = ObjectId(student_id)

        # Check for unreturned books
        active_issues = cols["issue_records"].count_documents({
            "student_id": oid,
            "status": "Issued"
        })

        if active_issues > 0:
            return {
                "success": False,
                "message": (
                    f"Cannot delete this student! The student currently has {active_issues} "
                    "unreturned book(s). All borrowed books must be returned first."
                )
            }

        student = cols["students"].find_one({"_id": oid})
        if not student:
            return {"success": False, "message": "Student not found."}

        cols["students"].delete_one({"_id": oid})
        return {"success": True, "message": f"Student '{student.get('student_name')}' deleted successfully."}

    @staticmethod
    def get_student_history(student_id: str) -> list:
        """
        Get complete borrowing history for a specific student with book details populated.
        """
        cols = get_collections()
        if not cols or not ObjectId.is_valid(student_id):
            return []

        pipeline = [
            {"$match": {"student_id": ObjectId(student_id)}},
            {
                "$lookup": {
                    "from": "books",
                    "localField": "book_id",
                    "foreignField": "_id",
                    "as": "book"
                }
            },
            {"$unwind": {"path": "$book", "preserveNullAndEmptyArrays": True}},
            {"$sort": {"issue_date": -1}}
        ]

        return list(cols["issue_records"].aggregate(pipeline))

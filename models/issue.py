"""
Issue Records Model and Data Operations.
Handles book issuing, returns, stock synchronization, and borrowing history.
"""
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from database import get_collections

class IssueModel:
    """Handles issue and return transactions with atomic inventory tracking."""

    @staticmethod
    def issue_book(book_id: str, student_id: str, issue_date_str: str = None, due_date_str: str = None) -> dict:
        """
        Issue a book to a student.
        Atomically decrements available_copies and creates an issue record.
        """
        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected."}

        if not ObjectId.is_valid(book_id):
            return {"success": False, "message": "Invalid book ID selected."}
        if not ObjectId.is_valid(student_id):
            return {"success": False, "message": "Invalid student ID selected."}

        book_oid = ObjectId(book_id)
        student_oid = ObjectId(student_id)

        # 1. Verify student exists
        student = cols["students"].find_one({"_id": student_oid})
        if not student:
            return {"success": False, "message": "Selected student does not exist."}

        # 2. Verify book exists and has stock
        book = cols["books"].find_one({"_id": book_oid})
        if not book:
            return {"success": False, "message": "Selected book does not exist."}

        # Optional check: does the student already have an active issue for THIS EXACT book?
        existing_issue = cols["issue_records"].find_one({
            "book_id": book_oid,
            "student_id": student_oid,
            "status": "Issued"
        })
        if existing_issue:
            return {
                "success": False,
                "message": f"Student '{student.get('student_name')}' already currently has a copy of '{book.get('title')}' issued."
            }

        # Parse dates
        now = datetime.now(timezone.utc)
        if issue_date_str:
            try:
                issue_date = datetime.strptime(issue_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                issue_date = now
        else:
            issue_date = now

        if due_date_str:
            try:
                due_date = datetime.strptime(due_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                due_date = issue_date + timedelta(days=14)
        else:
            due_date = issue_date + timedelta(days=14)

        if due_date < issue_date:
            return {"success": False, "message": "Due date cannot be earlier than issue date."}

        # 3. Safe Atomic Inventory Check & Decrement
        # Atomic update ensures no two parallel requests can issue a book beyond available copies
        update_result = cols["books"].update_one(
            {"_id": book_oid, "available_copies": {"$gt": 0}},
            {"$inc": {"available_copies": -1}}
        )

        if update_result.matched_count == 0:
            return {
                "success": False,
                "message": f"Sorry, '{book.get('title')}' is currently out of stock (0 available copies)."
            }

        # 4. Insert Issue Record
        issue_doc = {
            "book_id": book_oid,
            "student_id": student_oid,
            "issue_date": issue_date,
            "due_date": due_date,
            "return_date": None,
            "status": "Issued",
            "created_at": now
        }

        try:
            res = cols["issue_records"].insert_one(issue_doc)
            return {
                "success": True,
                "message": f"Book '{book.get('title')}' successfully issued to {student.get('student_name')} ({student.get('roll_no')}).",
                "issue_id": str(res.inserted_id)
            }
        except Exception as e:
            # Rollback book stock if record insertion fails
            cols["books"].update_one({"_id": book_oid}, {"$inc": {"available_copies": 1}})
            return {"success": False, "message": f"Failed to record book issue: {str(e)}"}

    @staticmethod
    def return_book(issue_id: str, return_date_str: str = None) -> dict:
        """
        Return an issued book.
        Marks record as 'Returned', sets return_date, and increments available_copies.
        Prevents duplicate returns.
        """
        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected."}

        if not ObjectId.is_valid(issue_id):
            return {"success": False, "message": "Invalid issue record ID."}

        issue_oid = ObjectId(issue_id)

        # 1. Find active issue record
        issue_record = cols["issue_records"].find_one({"_id": issue_oid})
        if not issue_record:
            return {"success": False, "message": "Issue record not found."}

        if issue_record.get("status") == "Returned":
            return {
                "success": False,
                "message": f"This book was already returned on {issue_record.get('return_date')}."
            }

        # Parse return date
        now = datetime.now(timezone.utc)
        if return_date_str:
            try:
                return_date = datetime.strptime(return_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                return_date = now
        else:
            return_date = now

        # 2. Atomic update to mark as Returned only if status is currently 'Issued'
        res = cols["issue_records"].update_one(
            {"_id": issue_oid, "status": "Issued"},
            {"$set": {"status": "Returned", "return_date": return_date, "updated_at": now}}
        )

        if res.modified_count == 0:
            return {"success": False, "message": "Book is already returned or could not be updated."}

        # 3. Restore book inventory
        cols["books"].update_one(
            {"_id": issue_record["book_id"]},
            {"$inc": {"available_copies": 1}}
        )

        return {
            "success": True,
            "message": "Book returned successfully! Stock inventory restored."
        }

    @staticmethod
    def get_all_issues(status_filter: str = "all", search_query: str = None) -> list:
        """
        Fetch issue records populated with book and student details.
        Supports status filter: 'all', 'Issued', 'Returned', 'overdue'.
        """
        cols = get_collections()
        if not cols:
            return []

        pipeline = [
            {
                "$lookup": {
                    "from": "books",
                    "localField": "book_id",
                    "foreignField": "_id",
                    "as": "book"
                }
            },
            {"$unwind": {"path": "$book", "preserveNullAndEmptyArrays": True}},
            {
                "$lookup": {
                    "from": "students",
                    "localField": "student_id",
                    "foreignField": "_id",
                    "as": "student"
                }
            },
            {"$unwind": {"path": "$student", "preserveNullAndEmptyArrays": True}}
        ]

        # Filtering
        match_conditions = {}
        now = datetime.now(timezone.utc)

        if status_filter == "Issued":
            match_conditions["status"] = "Issued"
        elif status_filter == "Returned":
            match_conditions["status"] = "Returned"
        elif status_filter == "overdue":
            match_conditions["status"] = "Issued"
            match_conditions["due_date"] = {"$lt": now}

        if search_query and search_query.strip():
            sq = search_query.strip()
            match_conditions["$or"] = [
                {"book.title": {"$regex": sq, "$options": "i"}},
                {"book.isbn": {"$regex": sq, "$options": "i"}},
                {"student.student_name": {"$regex": sq, "$options": "i"}},
                {"student.roll_no": {"$regex": sq, "$options": "i"}}
            ]

        if match_conditions:
            pipeline.append({"$match": match_conditions})

        # Sort by issue date descending
        pipeline.append({"$sort": {"issue_date": -1}})

        records = list(cols["issue_records"].aggregate(pipeline))

        # Add computed is_overdue flag
        for rec in records:
            if rec.get("status") == "Issued" and rec.get("due_date"):
                rec["is_overdue"] = rec["due_date"] < now
            else:
                rec["is_overdue"] = False

        return records

    @staticmethod
    def get_active_issues(search_query: str = None) -> list:
        """Fetch all currently issued (unreturned) books."""
        return IssueModel.get_all_issues(status_filter="Issued", search_query=search_query)

    @staticmethod
    def get_recent_activity(limit: int = 10) -> list:
        """Fetch most recent issue and return events for dashboard."""
        cols = get_collections()
        if not cols:
            return []

        pipeline = [
            {
                "$lookup": {
                    "from": "books",
                    "localField": "book_id",
                    "foreignField": "_id",
                    "as": "book"
                }
            },
            {"$unwind": {"path": "$book", "preserveNullAndEmptyArrays": True}},
            {
                "$lookup": {
                    "from": "students",
                    "localField": "student_id",
                    "foreignField": "_id",
                    "as": "student"
                }
            },
            {"$unwind": {"path": "$student", "preserveNullAndEmptyArrays": True}},
            {"$sort": {"issue_date": -1}},
            {"$limit": limit}
        ]

        return list(cols["issue_records"].aggregate(pipeline))

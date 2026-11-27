"""
Book Model and Data Operations.
"""
from datetime import datetime, timezone
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from database import get_collections

class BookModel:
    """Handles CRUD operations and business logic for Books."""

    @staticmethod
    def create_book(data: dict) -> dict:
        """
        Validate and insert a new book into the database.
        Returns: {"success": bool, "message": str, "book_id": str | None}
        """
        title = data.get("title", "").strip()
        author = data.get("author", "").strip()
        category = data.get("category", "").strip()
        isbn = data.get("isbn", "").strip()
        publisher = data.get("publisher", "").strip()
        
        # Validation: required fields
        if not title:
            return {"success": False, "message": "Book title is required."}
        if not author:
            return {"success": False, "message": "Author name is required."}

        # Validate publication year
        try:
            year_val = data.get("publication_year")
            publication_year = int(year_val) if year_val else datetime.now(timezone.utc).year
        except (ValueError, TypeError):
            return {"success": False, "message": "Publication year must be a valid number."}

        # Validate total copies
        try:
            total_copies = int(data.get("total_copies", 1))
            if total_copies < 1:
                return {"success": False, "message": "Total copies must be at least 1."}
        except (ValueError, TypeError):
            return {"success": False, "message": "Total copies must be a valid number."}

        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected. Please check configuration."}

        # Build book document
        book_doc = {
            "title": title,
            "author": author,
            "category": category or "General",
            "publisher": publisher,
            "publication_year": publication_year,
            "total_copies": total_copies,
            "available_copies": total_copies,
            "created_at": datetime.now(timezone.utc)
        }

        # Include ISBN only if non-empty to respect sparse unique index
        if isbn:
            book_doc["isbn"] = isbn

        try:
            res = cols["books"].insert_one(book_doc)
            return {
                "success": True,
                "message": f"Book '{title}' added successfully!",
                "book_id": str(res.inserted_id)
            }
        except DuplicateKeyError:
            return {
                "success": False,
                "message": f"A book with ISBN '{isbn}' already exists in the system."
            }
        except Exception as e:
            return {"success": False, "message": f"Error adding book: {str(e)}"}

    @staticmethod
    def get_all_books(search_query: str = None) -> list:
        """
        Fetch all books with optional search filtering by title, author, category, or ISBN.
        """
        cols = get_collections()
        if not cols:
            return []

        query = {}
        if search_query and search_query.strip():
            sq = search_query.strip()
            query = {
                "$or": [
                    {"title": {"$regex": sq, "$options": "i"}},
                    {"author": {"$regex": sq, "$options": "i"}},
                    {"category": {"$regex": sq, "$options": "i"}},
                    {"isbn": {"$regex": sq, "$options": "i"}},
                    {"publisher": {"$regex": sq, "$options": "i"}}
                ]
            }

        cursor = cols["books"].find(query).sort("created_at", -1)
        return list(cursor)

    @staticmethod
    def get_book_by_id(book_id: str) -> dict | None:
        """Fetch a single book by its MongoDB ObjectId string."""
        cols = get_collections()
        if not cols:
            return None

        if not ObjectId.is_valid(book_id):
            return None

        return cols["books"].find_one({"_id": ObjectId(book_id)})

    @staticmethod
    def update_book(book_id: str, data: dict) -> dict:
        """
        Update an existing book's details.
        Safely adjusts available copies when total copies is modified.
        """
        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected."}

        if not ObjectId.is_valid(book_id):
            return {"success": False, "message": "Invalid book ID."}

        existing_book = cols["books"].find_one({"_id": ObjectId(book_id)})
        if not existing_book:
            return {"success": False, "message": "Book not found."}

        title = data.get("title", "").strip()
        author = data.get("author", "").strip()
        category = data.get("category", "").strip()
        isbn = data.get("isbn", "").strip()
        publisher = data.get("publisher", "").strip()

        if not title:
            return {"success": False, "message": "Book title cannot be empty."}
        if not author:
            return {"success": False, "message": "Author cannot be empty."}

        try:
            year_val = data.get("publication_year")
            publication_year = int(year_val) if year_val else existing_book.get("publication_year", 2024)
        except (ValueError, TypeError):
            return {"success": False, "message": "Invalid publication year."}

        try:
            new_total = int(data.get("total_copies", existing_book.get("total_copies", 1)))
            if new_total < 1:
                return {"success": False, "message": "Total copies must be at least 1."}
        except (ValueError, TypeError):
            return {"success": False, "message": "Invalid total copies count."}

        # Calculate currently issued copies: total - available
        old_total = existing_book.get("total_copies", 1)
        old_available = existing_book.get("available_copies", old_total)
        currently_issued = old_total - old_available

        if new_total < currently_issued:
            return {
                "success": False,
                "message": (
                    f"Cannot reduce total copies to {new_total}. "
                    f"There are currently {currently_issued} copies issued to students."
                )
            }

        # New available copies adjusted
        new_available = new_total - currently_issued

        update_fields = {
            "title": title,
            "author": author,
            "category": category or "General",
            "publisher": publisher,
            "publication_year": publication_year,
            "total_copies": new_total,
            "available_copies": new_available,
            "updated_at": datetime.now(timezone.utc)
        }

        # ISBN handling
        unset_fields = {}
        if isbn:
            update_fields["isbn"] = isbn
        else:
            unset_fields["isbn"] = ""

        update_doc = {"$set": update_fields}
        if unset_fields:
            update_doc["$unset"] = unset_fields

        try:
            cols["books"].update_one({"_id": ObjectId(book_id)}, update_doc)
            return {"success": True, "message": f"Book '{title}' updated successfully."}
        except DuplicateKeyError:
            return {
                "success": False,
                "message": f"ISBN '{isbn}' is already assigned to another book."
            }
        except Exception as e:
            return {"success": False, "message": f"Error updating book: {str(e)}"}

    @staticmethod
    def delete_book(book_id: str) -> dict:
        """
        Delete a book document.
        Prevent deletion if there are active issue records for this book.
        """
        cols = get_collections()
        if not cols:
            return {"success": False, "message": "Database not connected."}

        if not ObjectId.is_valid(book_id):
            return {"success": False, "message": "Invalid book ID."}

        oid = ObjectId(book_id)

        # Check for active issued copies
        active_issues_count = cols["issue_records"].count_documents({
            "book_id": oid,
            "status": "Issued"
        })

        if active_issues_count > 0:
            return {
                "success": False,
                "message": (
                    f"Cannot delete this book! There are {active_issues_count} copy/copies "
                    "currently issued to students. All copies must be returned before deleting."
                )
            }

        # Check if book exists
        book = cols["books"].find_one({"_id": oid})
        if not book:
            return {"success": False, "message": "Book not found."}

        # Safe to delete
        cols["books"].delete_one({"_id": oid})
        return {"success": True, "message": f"Book '{book.get('title')}' deleted successfully."}

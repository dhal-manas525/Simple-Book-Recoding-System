"""
Book Management Routes.
Handles book CRUD operations and search.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models.book import BookModel
from models import serialize_doc
from database import get_connection_status

book_bp = Blueprint("books", __name__)

@book_bp.route("/books")
def list_books():
    """Display all books with search functionality."""
    search_query = request.args.get("q", "").strip()
    books = BookModel.get_all_books(search_query)
    conn_status = get_connection_status()

    return render_template(
        "books.html",
        books=serialize_doc(books),
        search_query=search_query,
        conn_status=conn_status,
        active_page="books"
    )

@book_bp.route("/books/add", methods=["POST"])
def add_book():
    """Add a new book document."""
    # Check if request is JSON or Form
    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()

    result = BookModel.create_book(data)

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        status_code = 201 if result["success"] else 400
        return jsonify(result), status_code

    if result["success"]:
        flash(result["message"], "success")
    else:
        flash(result["message"], "danger")

    return redirect(url_for("books.list_books"))

@book_bp.route("/books/<book_id>")
def get_book_details(book_id):
    """Retrieve details for a single book (used by edit modal / view)."""
    book = BookModel.get_book_by_id(book_id)
    if not book:
        return jsonify({"success": False, "message": "Book not found."}), 404
    return jsonify({"success": True, "book": serialize_doc(book)}), 200

@book_bp.route("/books/<book_id>/edit", methods=["POST"])
def edit_book(book_id):
    """Update an existing book's details."""
    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()

    result = BookModel.update_book(book_id, data)

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    if result["success"]:
        flash(result["message"], "success")
    else:
        flash(result["message"], "danger")

    return redirect(url_for("books.list_books"))

@book_bp.route("/books/<book_id>/delete", methods=["POST"])
def delete_book(book_id):
    """Delete a book, ensuring no active issues exist."""
    result = BookModel.delete_book(book_id)

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    if result["success"]:
        flash(result["message"], "success")
    else:
        flash(result["message"], "danger")

    return redirect(url_for("books.list_books"))

@book_bp.route("/api/books")
def api_books():
    """REST endpoint returning all books."""
    search_query = request.args.get("q", "").strip()
    books = BookModel.get_all_books(search_query)
    return jsonify({"books": serialize_doc(books)}), 200

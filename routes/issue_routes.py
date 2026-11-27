"""
Book Issue and Return Routes.
Handles the issuing process, returns, stock management, and issue logs.
"""
from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models.book import BookModel
from models.student import StudentModel
from models.issue import IssueModel
from models import serialize_doc
from database import get_connection_status

issue_bp = Blueprint("issues", __name__)

@issue_bp.route("/issue", methods=["GET", "POST"])
def issue_book_view():
    """Display the issue book page and process issue requests."""
    conn_status = get_connection_status()

    if request.method == "POST":
        if request.is_json:
            data = request.get_json() or {}
        else:
            data = request.form.to_dict()

        book_id = data.get("book_id", "").strip()
        student_id = data.get("student_id", "").strip()
        issue_date = data.get("issue_date", "").strip()
        due_date = data.get("due_date", "").strip()

        result = IssueModel.issue_book(book_id, student_id, issue_date, due_date)

        if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
            status_code = 201 if result["success"] else 400
            return jsonify(result), status_code

        if result["success"]:
            flash(result["message"], "success")
            return redirect(url_for("issues.issue_history_view"))
        else:
            flash(result["message"], "danger")
            return redirect(url_for("issues.issue_book_view"))

    # GET: populate form data
    books = BookModel.get_all_books()
    students = StudentModel.get_all_students()

    now_utc = datetime.now(timezone.utc)
    today_str = now_utc.strftime("%Y-%m-%d")
    default_due_str = (now_utc + timedelta(days=14)).strftime("%Y-%m-%d")

    return render_template(
        "issue_book.html",
        books=serialize_doc(books),
        students=serialize_doc(students),
        today=today_str,
        default_due=default_due_str,
        conn_status=conn_status,
        active_page="issue"
    )

@issue_bp.route("/return")
def return_book_view():
    """Display active issued books ready to be returned."""
    search_query = request.args.get("q", "").strip()
    active_issues = IssueModel.get_active_issues(search_query)
    conn_status = get_connection_status()

    return render_template(
        "return_book.html",
        issues=serialize_doc(active_issues),
        search_query=search_query,
        today=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        conn_status=conn_status,
        active_page="return"
    )

@issue_bp.route("/return/<issue_id>", methods=["POST"])
def return_book_action(issue_id):
    """Process returning an issued book."""
    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()

    return_date = data.get("return_date", "").strip()
    result = IssueModel.return_book(issue_id, return_date)

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    if result["success"]:
        flash(result["message"], "success")
    else:
        flash(result["message"], "danger")

    return redirect(url_for("issues.return_book_view"))

@issue_bp.route("/history")
def issue_history_view():
    """Display full issue and return history with status filters."""
    status_filter = request.args.get("status", "all").strip()
    search_query = request.args.get("q", "").strip()
    issues = IssueModel.get_all_issues(status_filter, search_query)
    conn_status = get_connection_status()

    return render_template(
        "issue_history.html",
        issues=serialize_doc(issues),
        status_filter=status_filter,
        search_query=search_query,
        conn_status=conn_status,
        active_page="history"
    )

@issue_bp.route("/api/issues")
def api_issues():
    """REST endpoint for issues."""
    status_filter = request.args.get("status", "all").strip()
    search_query = request.args.get("q", "").strip()
    issues = IssueModel.get_all_issues(status_filter, search_query)
    return jsonify({"issues": serialize_doc(issues)}), 200

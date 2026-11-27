"""
Student Management Routes.
Handles student CRUD operations and borrowing history.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models.student import StudentModel
from models import serialize_doc
from database import get_connection_status

student_bp = Blueprint("students", __name__)

@student_bp.route("/students")
def list_students():
    """Display all registered students with search functionality."""
    search_query = request.args.get("q", "").strip()
    students = StudentModel.get_all_students(search_query)
    conn_status = get_connection_status()

    return render_template(
        "students.html",
        students=serialize_doc(students),
        search_query=search_query,
        conn_status=conn_status,
        active_page="students"
    )

@student_bp.route("/students/add", methods=["POST"])
def add_student():
    """Register a new student."""
    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()

    result = StudentModel.create_student(data)

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        status_code = 201 if result["success"] else 400
        return jsonify(result), status_code

    if result["success"]:
        flash(result["message"], "success")
    else:
        flash(result["message"], "danger")

    return redirect(url_for("students.list_students"))

@student_bp.route("/students/<student_id>")
def get_student_details(student_id):
    """Retrieve details for a single student (used by edit modal)."""
    student = StudentModel.get_student_by_id(student_id)
    if not student:
        return jsonify({"success": False, "message": "Student not found."}), 404
    return jsonify({"success": True, "student": serialize_doc(student)}), 200

@student_bp.route("/students/<student_id>/edit", methods=["POST"])
def edit_student(student_id):
    """Update student information."""
    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()

    result = StudentModel.update_student(student_id, data)

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    if result["success"]:
        flash(result["message"], "success")
    else:
        flash(result["message"], "danger")

    return redirect(url_for("students.list_students"))

@student_bp.route("/students/<student_id>/delete", methods=["POST"])
def delete_student(student_id):
    """Delete a student record if no active loans exist."""
    result = StudentModel.delete_student(student_id)

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    if result["success"]:
        flash(result["message"], "success")
    else:
        flash(result["message"], "danger")

    return redirect(url_for("students.list_students"))

@student_bp.route("/students/<student_id>/history")
def student_history(student_id):
    """Fetch complete borrowing history for a student."""
    student = StudentModel.get_student_by_id(student_id)
    if not student:
        flash("Student not found.", "danger")
        return redirect(url_for("students.list_students"))

    history = StudentModel.get_student_history(student_id)
    
    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({
            "success": True,
            "student": serialize_doc(student),
            "history": serialize_doc(history)
        }), 200

    conn_status = get_connection_status()
    return render_template(
        "student_history.html",
        student=serialize_doc(student),
        history=serialize_doc(history),
        conn_status=conn_status,
        active_page="students"
    )

@student_bp.route("/api/students")
def api_students():
    """REST endpoint returning all students."""
    search_query = request.args.get("q", "").strip()
    students = StudentModel.get_all_students(search_query)
    return jsonify({"students": serialize_doc(students)}), 200

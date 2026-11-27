"""
Dashboard Routes.
Handles the main landing page and statistics endpoints.
"""
from flask import Blueprint, render_template, jsonify
from models.dashboard import DashboardModel
from models.issue import IssueModel
from models import serialize_doc
from database import get_connection_status

dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/")
def index():
    """Render the dashboard overview."""
    stats = DashboardModel.get_statistics()
    recent_activity = IssueModel.get_recent_activity(limit=8)
    conn_status = get_connection_status()
    
    return render_template(
        "dashboard.html",
        stats=stats,
        recent_activity=serialize_doc(recent_activity),
        conn_status=conn_status,
        active_page="dashboard"
    )

@dashboard_bp.route("/api/dashboard/stats")
def api_stats():
    """REST endpoint for dashboard statistics."""
    stats = DashboardModel.get_statistics()
    return jsonify(stats), 200

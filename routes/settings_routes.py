"""
Settings and Database Diagnostics Routes.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from database import get_connection_status, connect_to_database, get_collections
from config import Config

settings_bp = Blueprint("settings", __name__)

@settings_bp.route("/settings")
def settings_view():
    """Display connection status, collection stats, and setup guidance."""
    conn_status = get_connection_status()
    counts = {"books": 0, "students": 0, "issues": 0}

    cols = get_collections()
    if cols:
        try:
            counts["books"] = cols["books"].count_documents({})
            counts["students"] = cols["students"].count_documents({})
            counts["issues"] = cols["issue_records"].count_documents({})
        except Exception:
            pass

    return render_template(
        "settings.html",
        conn_status=conn_status,
        masked_uri=Config.get_masked_uri(),
        database_name=Config.MONGODB_DATABASE,
        counts=counts,
        active_page="settings"
    )

@settings_bp.route("/settings/test-connection", methods=["POST"])
def test_connection():
    """Manually trigger a database ping / reconnection attempt."""
    connect_to_database()
    status = get_connection_status()

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify(status), 200

    if status["connected"]:
        flash(f"MongoDB Atlas is connected! Ping latency: {status['ping_ms']} ms", "success")
    else:
        flash(f"Connection failed: {status['message']}", "danger")

    return redirect(url_for("settings.settings_view"))

@settings_bp.route("/settings/seed", methods=["POST"])
def run_seed():
    """Trigger optional sample data seeding from UI."""
    from seed import seed_database
    res = seed_database()

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify(res), 200

    if res["success"]:
        flash(res["message"], "success")
    else:
        flash(res["message"], "danger")

    return redirect(url_for("settings.settings_view"))

"""
Main Application Entry Point for Book Recording System.
Initializes Flask app, registers blueprints, and connects to MongoDB Atlas.
"""
from flask import Flask, render_template, jsonify
from config import Config
from database import connect_to_database, get_connection_status
from routes.dashboard_routes import dashboard_bp
from routes.book_routes import book_bp
from routes.student_routes import student_bp
from routes.issue_routes import issue_bp
from routes.settings_routes import settings_bp

def create_app():
    """Application factory for Book Recording System."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    app.config["DEBUG"] = Config.DEBUG

    # Register Blueprints
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(book_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(issue_bp)
    app.register_blueprint(settings_bp)

    # Global template context processor
    @app.context_processor
    def inject_global_vars():
        """Make connection status available across all Jinja2 templates."""
        return {
            "conn_status": get_connection_status(),
            "app_name": "Book Recording System"
        }

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template("500.html"), 500

    return app


if __name__ == "__main__":
    print("\n" + "=" * 65)
    print("   BOOK RECORDING SYSTEM - MCA DBMS PROJECT")
    print("=" * 65)
    print("[1] Loading environment configuration...")
    
    # Connect and initialize MongoDB Atlas
    print("[2] Initializing MongoDB Atlas connection...")
    connect_to_database()

    app = create_app()

    status = get_connection_status()
    print("\n[3] System Readiness Status:")
    if status["connected"]:
        print("    >> Database: CONNECTED to MongoDB Atlas")
        print(f"    >> Ping:     {status['ping_ms']} ms")
    else:
        print("    >> Database: NOT CONNECTED (See instructions in terminal / Settings page)")

    print(f"\n[4] Starting Flask development server...")
    print(f"    >> Access application at: http://127.0.0.1:{Config.PORT}")
    print("=" * 65 + "\n")

    app.run(host="127.0.0.1", port=Config.PORT, debug=Config.DEBUG)

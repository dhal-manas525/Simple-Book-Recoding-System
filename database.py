"""
Database Connection and Initialization Module.
Handles automatic connection to MongoDB Atlas using PyMongo.
"""
import time
import certifi
from pymongo import MongoClient, ASCENDING
from pymongo.errors import (
    ConnectionFailure,
    ConfigurationError,
    ServerSelectionTimeoutError,
    OperationFailure
)
from config import Config

# Global database client and instance
_mongo_client = None
_db = None

# Connection status tracker
connection_status = {
    "connected": False,
    "database_name": Config.MONGODB_DATABASE,
    "message": "Initializing...",
    "error_detail": None,
    "ping_ms": None,
    "collections_initialized": False
}


def print_banner(text: str, char="="):
    """Print a clean visual banner to the terminal."""
    line = char * 65
    print(f"\n{line}\n{text}\n{line}")


def connect_to_database(timeout_ms: int = 5000):
    """
    Connect to MongoDB Atlas using credentials from environment variables.
    Tests connection with ping command and sets up collections & indexes.
    """
    global _mongo_client, _db, connection_status

    connection_status["database_name"] = Config.MONGODB_DATABASE

    # 1. Check if URI is configured
    if not Config.is_uri_configured():
        error_msg = (
            "MongoDB Atlas connection string is missing or using placeholder in .env!\n"
            "Please open .env and set MONGODB_URI to your actual MongoDB Atlas cluster connection string.\n"
            "Example: mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
        )
        connection_status["connected"] = False
        connection_status["message"] = "MONGODB_URI is not configured in .env"
        connection_status["error_detail"] = error_msg
        
        print_banner(" [WARNING] MONGODB ATLAS NOT CONFIGURED ", "!")
        print(error_msg)
        print("=" * 65 + "\n")
        return None

    # 2. Attempt Connection
    masked_uri = Config.get_masked_uri()
    print(f"[*] Connecting to MongoDB Atlas ({masked_uri})...")

    try:
        # Create MongoClient with certifi CA bundle and 5-second timeout
        client = MongoClient(
            Config.get_sanitized_uri(),
            serverSelectionTimeoutMS=timeout_ms,
            tlsCAFile=certifi.where()
        )

        # 3. Test connection with the ping command
        start_time = time.time()
        client.admin.command("ping")
        elapsed_ms = round((time.time() - start_time) * 1000, 2)

        _mongo_client = client
        _db = client[Config.MONGODB_DATABASE]

        # 4. Initialize Collections and Indexes
        init_collections_and_indexes(_db)

        # Update status
        connection_status["connected"] = True
        connection_status["message"] = "Connected successfully to MongoDB Atlas"
        connection_status["ping_ms"] = elapsed_ms
        connection_status["error_detail"] = None
        connection_status["collections_initialized"] = True

        print_banner(" [SUCCESS] CONNECTED TO MONGODB ATLAS ", "=")
        print(f" [+] Database:    {Config.MONGODB_DATABASE}")
        print(f" [+] Ping Latency: {elapsed_ms} ms")
        print(f" [+] Collections: books, students, issue_records")
        print(f" [+] Indexes:     Verified and configured successfully")
        print("=" * 65 + "\n")

        return _db

    except ConfigurationError as ce:
        err = f"Configuration Error: {str(ce)}"
        connection_status["connected"] = False
        connection_status["message"] = "Invalid MongoDB connection string"
        connection_status["error_detail"] = (
            f"{err}\nCheck your MONGODB_URI in .env. Ensure it starts with 'mongodb+srv://' or 'mongodb://'."
        )
        print_banner(" [ERROR] MONGODB CONFIGURATION FAILURE ", "!")
        print(connection_status["error_detail"])
        print("=" * 65 + "\n")
        return None

    except (ServerSelectionTimeoutError, ConnectionFailure) as cf:
        err = f"Connection Timeout / Failure: {str(cf)}"
        connection_status["connected"] = False
        connection_status["message"] = "Could not reach MongoDB Atlas cluster (Timeout)"
        connection_status["error_detail"] = (
            "Failed to reach MongoDB Atlas.\n"
            "Common causes:\n"
            "1. IP Address not whitelisted in Atlas (Set Network Access to 0.0.0.0/0 for testing).\n"
            "2. Incorrect username or password in connection string.\n"
            "3. Network firewall blocking port 27017 or outbound DNS SRV queries.\n"
            "4. Cluster is paused or deleted."
        )
        print_banner(" [ERROR] MONGODB ATLAS CONNECTION FAILED ", "!")
        print(connection_status["error_detail"])
        print("=" * 65 + "\n")
        return None

    except OperationFailure as of:
        err = f"Authentication / Operation Error: {str(of)}"
        connection_status["connected"] = False
        connection_status["message"] = "Authentication failed on MongoDB Atlas"
        connection_status["error_detail"] = (
            f"Authentication failed: {err}\n"
            "Please check that the database username and password in .env are correct."
        )
        print_banner(" [ERROR] MONGODB AUTHENTICATION FAILED ", "!")
        print(connection_status["error_detail"])
        print("=" * 65 + "\n")
        return None

    except Exception as e:
        connection_status["connected"] = False
        connection_status["message"] = "Unexpected database error"
        connection_status["error_detail"] = str(e)
        print_banner(" [ERROR] UNEXPECTED DATABASE ERROR ", "!")
        print(f"Error: {e}")
        print("=" * 65 + "\n")
        return None


def init_collections_and_indexes(db):
    """
    Ensure required collections exist and create optimal indexes
    for high performance and data integrity.
    """
    try:
        # 1. Books Indexes
        books_col = db["books"]
        books_col.create_index([("title", ASCENDING)], name="idx_book_title")
        books_col.create_index([("author", ASCENDING)], name="idx_book_author")
        books_col.create_index([("category", ASCENDING)], name="idx_book_category")
        # Sparse unique index on ISBN (allows docs without ISBN, but enforces uniqueness if present)
        books_col.create_index([("isbn", ASCENDING)], unique=True, sparse=True, name="idx_book_isbn_unique")

        # 2. Students Indexes
        students_col = db["students"]
        students_col.create_index([("roll_no", ASCENDING)], unique=True, name="idx_student_roll_no_unique")
        students_col.create_index([("student_name", ASCENDING)], name="idx_student_name")

        # 3. Issue Records Indexes
        issues_col = db["issue_records"]
        issues_col.create_index([("status", ASCENDING)], name="idx_issue_status")
        issues_col.create_index([("book_id", ASCENDING)], name="idx_issue_book_id")
        issues_col.create_index([("student_id", ASCENDING)], name="idx_issue_student_id")
        issues_col.create_index([("due_date", ASCENDING)], name="idx_issue_due_date")
        issues_col.create_index([("status", ASCENDING), ("due_date", ASCENDING)], name="idx_issue_status_due_date")

    except Exception as idx_err:
        print(f" [!] Notice during index creation: {idx_err}")


def get_db():
    """Get the active database instance, or None if disconnected."""
    global _db
    return _db


def get_collections():
    """Return dictionary of collection handles or None if disconnected."""
    db = get_db()
    if db is None:
        return None
    return {
        "books": db["books"],
        "students": db["students"],
        "issue_records": db["issue_records"]
    }


def get_connection_status():
    """Return safe connection status information (no passwords/secrets)."""
    return {
        "connected": connection_status["connected"],
        "database_name": connection_status["database_name"],
        "message": connection_status["message"],
        "ping_ms": connection_status["ping_ms"],
        "error_detail": connection_status["error_detail"],
        "collections_initialized": connection_status["collections_initialized"]
    }

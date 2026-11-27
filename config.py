import os
import re
import urllib.parse
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Application configuration settings."""
    MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
    MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "book_record_system").strip()
    SECRET_KEY = os.getenv("SECRET_KEY", "default-dev-secret-key-mca-project-2024")
    PORT = int(os.getenv("PORT", 5000))
    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "yes")

    @classmethod
    def is_uri_configured(cls) -> bool:
        """Check if MONGODB_URI is provided and not a placeholder."""
        if not cls.MONGODB_URI:
            return False
        placeholders = [
            "your_mongodb_atlas_connection_string",
            "your_connection_string",
            "<username>",
            "<password>",
            "replace_with"
        ]
        return not any(p in cls.MONGODB_URI for p in placeholders)

    @classmethod
    def get_sanitized_uri(cls) -> str:
        """
        Sanitize and escape username/password in MongoDB URI to comply with RFC 3986
        when passwords contain characters like '@', '#', '$', or '!'.
        """
        uri = cls.MONGODB_URI
        if not uri:
            return ""

        for prefix in ["mongodb+srv://", "mongodb://"]:
            if uri.startswith(prefix):
                rest = uri[len(prefix):]
                if "@" in rest:
                    last_at = rest.rfind("@")
                    userinfo = rest[:last_at]
                    host_part = rest[last_at + 1:]
                    if ":" in userinfo:
                        user, pwd = userinfo.split(":", 1)
                        encoded_user = urllib.parse.quote_plus(urllib.parse.unquote_plus(user))
                        encoded_pwd = urllib.parse.quote_plus(urllib.parse.unquote_plus(pwd))
                        return f"{prefix}{encoded_user}:{encoded_pwd}@{host_part}"
                break
        return uri

    @classmethod
    def get_masked_uri(cls) -> str:
        """
        Return a safely masked version of the MongoDB URI for terminal logs,
        hiding the password to prevent accidental leakage.
        """
        if not cls.MONGODB_URI:
            return "Not Configured"
        # Mask password in mongodb:// or mongodb+srv://
        # Pattern matches :password@
        masked = re.sub(r":([^@/]+)@", r":****@", cls.MONGODB_URI)
        return masked


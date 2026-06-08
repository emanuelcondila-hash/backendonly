import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'mtc-system-secret-key-2025-ultra-secure')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440

# Database Configuration
DB_CONFIG = {
    'host': os.environ.get('MYSQL_HOST', 'localhost'),
    'port': int(os.environ.get('MYSQL_PORT', 3306)),
    'user': os.environ.get('MYSQL_USER', 'root'),
    'password': os.environ.get('MYSQL_PASSWORD', ''),
    'db': os.environ.get('MYSQL_DB', 'redesigned'),
    'autocommit': True
}

# CORS Configuration
CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:3000').split(',')

# Upload Configuration
UPLOAD_DIR = Path("/app/frontend/public/uploads")
BEFORE_AFTER_DIR = UPLOAD_DIR / "before-after"

# Role permissions mapping
ROLE_PERMISSIONS = {
    "super_admin": ["manage_users", "manage_reviews", "manage_clients", "manage_images", "manage_settings", "view_logs", "view_stats"],
    "admin": ["manage_reviews", "manage_clients", "manage_images", "manage_settings", "view_logs", "view_stats"],
    "moderator": ["manage_reviews", "view_stats"],
    "editor": ["manage_images", "manage_settings", "view_stats"]
}

def check_permission(user_role: str, required_permission: str) -> bool:
    """Check if user role has the required permission"""
    return required_permission in ROLE_PERMISSIONS.get(user_role, [])

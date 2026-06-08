from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
import uuid
import aiomysql
import bcrypt
import logging
from config import DB_CONFIG

# Database pool
db_pool = None

# ==================== PYDANTIC MODELS ====================

class Review(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    review_title: str
    review_text: str
    rating: int = Field(ge=1, le=5)
    review_type: str = "presentation"
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    approved: bool = False

class ReviewCreate(BaseModel):
    client_name: str
    review_title: str
    review_text: str
    rating: int
    review_type: str = "presentation"
    agent_name: str = ""

class ClientRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    phone: str
    request_type: str
    status: str = "pending"
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None

class ClientRequestCreate(BaseModel):
    phone: str
    request_type: str

class ContactMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    phone: str
    message: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "new"

class ContactMessageCreate(BaseModel):
    name: str
    email: str
    phone: str
    message: str

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UpdateClientStatus(BaseModel):
    status: str
    notes: Optional[str] = None

class SubscriptionInquiry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    phone: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "new"

class SubscriptionInquiryCreate(BaseModel):
    name: str
    phone: str

class AdminUser(BaseModel):
    id: str
    username: str
    role: str
    permissions: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    last_login: Optional[datetime] = None

class AdminUserCreate(BaseModel):
    username: str
    password: str
    role: str = "admin"
    permissions: Optional[str] = None

class AdminUserUpdate(BaseModel):
    role: Optional[str] = None
    permissions: Optional[str] = None
    is_active: Optional[bool] = None

class ChangePasswordRequest(BaseModel):
    user_id: str
    new_password: str

# ==================== DATABASE FUNCTIONS ====================

async def get_db():
    return await db_pool.acquire()

async def init_db():
    global db_pool
    db_pool = await aiomysql.create_pool(**DB_CONFIG)
    
    async with db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            # Create tables
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id VARCHAR(36) PRIMARY KEY,
                    client_name VARCHAR(255),
                    review_title VARCHAR(255),
                    review_text TEXT,
                    rating INT,
                    review_type VARCHAR(50),
                    date DATETIME,
                    approved BOOLEAN DEFAULT FALSE
                )
            """)
            
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS client_requests (
                    id VARCHAR(36) PRIMARY KEY,
                    phone VARCHAR(50),
                    request_type VARCHAR(50),
                    status VARCHAR(50),
                    date DATETIME,
                    notes TEXT
                )
            """)
            
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS admin_users (
                    id VARCHAR(36) PRIMARY KEY,
                    username VARCHAR(100) UNIQUE,
                    password_hash TEXT,
                    created_at DATETIME
                )
            """)
            
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS contact_messages (
                    id VARCHAR(36) PRIMARY KEY,
                    name VARCHAR(255),
                    email VARCHAR(255),
                    phone VARCHAR(50),
                    message TEXT,
                    date DATETIME,
                    status VARCHAR(50) DEFAULT 'new'
                )
            """)
            
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS subscription_inquiries (
                    id VARCHAR(36) PRIMARY KEY,
                    name VARCHAR(255),
                    phone VARCHAR(50),
                    date DATETIME,
                    status VARCHAR(50) DEFAULT 'new'
                )
            """)
            
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    id VARCHAR(36) PRIMARY KEY,
                    setting_key VARCHAR(255) UNIQUE,
                    setting_value TEXT,
                    updated_at DATETIME
                )
            """)
            
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS logs (
                    id VARCHAR(36) PRIMARY KEY,
                    action VARCHAR(255),
                    user VARCHAR(255),
                    details TEXT,
                    timestamp DATETIME
                )
            """)
            
            await cur.execute("""
                CREATE TABLE IF NOT EXISTS before_after_images (
                    id VARCHAR(36) PRIMARY KEY,
                    before_image_url TEXT,
                    after_image_url TEXT,
                    title VARCHAR(255),
                    description TEXT,
                    display_order INT DEFAULT 0,
                    created_at DATETIME
                )
            """)
    
    # Create default admin
    async with db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM admin_users WHERE username='admin'")
            if not await cur.fetchone():
                password_hash = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt())
                await cur.execute(
                    "INSERT INTO admin_users (id, username, password_hash, created_at) VALUES (%s, %s, %s, %s)",
                    (str(uuid.uuid4()), 'admin', password_hash.decode('utf-8'), datetime.now())
                )
                logging.info("Default admin created")

async def close_db():
    if db_pool:
        db_pool.close()
        await db_pool.wait_closed()

async def create_log(action: str, user: str, details: str):
    async with db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO logs (id, action, user, details, timestamp) VALUES (%s, %s, %s, %s, %s)",
                (str(uuid.uuid4()), action, user, details, datetime.now())
            )

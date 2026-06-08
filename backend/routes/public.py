from fastapi import APIRouter
import aiomysql
from models import database

router = APIRouter()

# ==================== REVIEWS ====================

@router.get("/get_reviews")
async def get_reviews():
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM reviews WHERE approved=1 ORDER BY date DESC")
            return await cur.fetchall()

@router.get("/get_reviews_by_type")
async def get_reviews_by_type(review_type: str = "presentation"):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT * FROM reviews WHERE approved=1 AND review_type=%s ORDER BY date DESC",
                (review_type,)
            )
            return await cur.fetchall()

@router.post("/add_review")
async def add_review(review: database.ReviewCreate):
    review_obj = database.Review(**review.dict())
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO reviews (id, client_name, review_title, review_text, rating, review_type, agent_name, date, approved) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (review_obj.id, review_obj.client_name, review_obj.review_title, review_obj.review_text, review_obj.rating, review_obj.review_type, review.agent_name, review_obj.date, review_obj.approved)
            )
    return review_obj

# ==================== CLIENT REQUESTS ====================

@router.post("/add_client_request")
async def add_client_request(request: database.ClientRequestCreate):
    req_obj = database.ClientRequest(**request.dict())
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO client_requests (id, phone, request_type, status, date, notes) VALUES (%s, %s, %s, %s, %s, %s)",
                (req_obj.id, req_obj.phone, req_obj.request_type, req_obj.status, req_obj.date, req_obj.notes)
            )
    return req_obj

# ==================== CONTACT MESSAGES ====================

@router.post("/add_contact_message")
async def add_contact_message(message: database.ContactMessageCreate):
    msg_obj = database.ContactMessage(**message.dict())
    msg_obj.status = "nou"  # Set default status to "nou"
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO contact_messages (id, name, email, phone, message, date, status) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (msg_obj.id, msg_obj.name, msg_obj.email, msg_obj.phone, msg_obj.message, msg_obj.date, msg_obj.status)
            )
    return msg_obj

# ==================== SUBSCRIPTION INQUIRIES ====================

@router.post("/add_subscription_inquiry")
async def add_subscription_inquiry(inquiry: database.SubscriptionInquiryCreate):
    inquiry_obj = database.SubscriptionInquiry(**inquiry.dict())
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO subscription_inquiries (id, name, phone, date, status) VALUES (%s, %s, %s, %s, %s)",
                (inquiry_obj.id, inquiry_obj.name, inquiry_obj.phone, inquiry_obj.date, inquiry_obj.status)
            )
    return inquiry_obj

# ==================== BEFORE/AFTER GALLERY ====================

@router.get("/get_before_after_images")
async def get_before_after_images():
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM before_after_images ORDER BY display_order ASC, created_at DESC")
            return await cur.fetchall()

# ==================== SETTINGS ====================

@router.get("/get_settings")
async def get_settings():
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT setting_key, setting_value FROM settings")
            settings_rows = await cur.fetchall()
            settings = {}
            for row in settings_rows:
                key = row['setting_key']
                value = row['setting_value']
                if key == 'agents':
                    import json
                    settings[key] = json.loads(value)
                else:
                    settings[key] = value
            return settings

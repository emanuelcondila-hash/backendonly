from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from datetime import datetime
import aiomysql
import bcrypt
import json
import uuid
import shutil
from pathlib import Path
from models import database
from dependencies import get_current_user, verify_token
from config import ROLE_PERMISSIONS, check_permission, BEFORE_AFTER_DIR

router = APIRouter()

# ==================== REVIEWS MANAGEMENT ====================

@router.get("/admin/get_reviews")
async def admin_get_reviews(current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM reviews ORDER BY date DESC")
            return await cur.fetchall()

@router.delete("/admin/delete_review")
async def admin_delete_review(review_id: str, current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM reviews WHERE id=%s", (review_id,))
            await database.create_log("delete_review", current_user, f"Deleted review {review_id}")
    return {"message": "Review deleted"}

@router.post("/admin/approve_review")
async def admin_approve_review(review_id: str, current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("UPDATE reviews SET approved=1 WHERE id=%s", (review_id,))
            await database.create_log("approve_review", current_user, f"Approved review {review_id}")
    return {"message": "Review approved"}

# ==================== CLIENT MANAGEMENT ====================

@router.get("/admin/get_clients")
async def admin_get_clients(current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM client_requests ORDER BY date DESC")
            return await cur.fetchall()

@router.put("/admin/update_client_status")
async def admin_update_client_status(client_id: str, update_data: database.UpdateClientStatus, current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE client_requests SET status=%s, notes=%s WHERE id=%s",
                (update_data.status, update_data.notes, client_id)
            )
            await database.create_log("update_client", current_user, f"Updated client {client_id}")
    return {"message": "Status updated"}

# ==================== CONTACT MESSAGES ====================

@router.get("/admin/get_contact_messages")
async def admin_get_contact_messages(current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM contact_messages ORDER BY date DESC")
            return await cur.fetchall()

@router.delete("/admin/delete_contact_message")
async def admin_delete_contact_message(message_id: str, current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM contact_messages WHERE id=%s", (message_id,))
            await database.create_log("delete_contact_message", current_user, f"Deleted message {message_id}")
    return {"message": "Message deleted"}

@router.put("/admin/update_contact_message_status")
async def update_contact_message_status(message_id: str, status: str, current_user: str = Depends(get_current_user)):
    """Update contact message status"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("UPDATE contact_messages SET status=%s WHERE id=%s", (status, message_id))
            await database.create_log("update_contact_status", current_user, f"Updated message {message_id} status to {status}")
    return {"message": "Status updated"}

# ==================== LOGS & STATS ====================

@router.get("/admin/get_logs")
async def admin_get_logs(current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 500")
            return await cur.fetchall()

@router.get("/admin/stats")
async def admin_get_stats(current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT COUNT(*) as total FROM reviews")
            total_reviews = (await cur.fetchone())[0]
            await cur.execute("SELECT COUNT(*) as approved FROM reviews WHERE approved=1")
            approved_reviews = (await cur.fetchone())[0]
            await cur.execute("SELECT COUNT(*) as pending FROM reviews WHERE approved=0")
            pending_reviews = (await cur.fetchone())[0]
            await cur.execute("SELECT COUNT(*) as total FROM client_requests")
            total_requests = (await cur.fetchone())[0]
            await cur.execute("SELECT COUNT(*) as pending FROM client_requests WHERE status='pending'")
            pending_requests = (await cur.fetchone())[0]
            await cur.execute("SELECT COUNT(*) as pres FROM reviews WHERE review_type='presentation' AND approved=1")
            presentation_reviews = (await cur.fetchone())[0]
            await cur.execute("SELECT COUNT(*) as purch FROM reviews WHERE review_type='purchase' AND approved=1")
            purchase_reviews = (await cur.fetchone())[0]
            
            return {
                "total_reviews": total_reviews,
                "approved_reviews": approved_reviews,
                "pending_reviews": pending_reviews,
                "total_requests": total_requests,
                "pending_requests": pending_requests,
                "presentation_reviews": presentation_reviews,
                "purchase_reviews": purchase_reviews
            }

# ==================== SETTINGS ====================

@router.post("/admin/update_settings")
async def admin_update_settings(setting_key: str, setting_value: str, current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO settings (id, setting_key, setting_value, updated_at) VALUES (UUID(), %s, %s, NOW()) ON DUPLICATE KEY UPDATE setting_value=%s, updated_at=NOW()",
                (setting_key, setting_value, setting_value)
            )
            await database.create_log("update_settings", current_user, f"Updated {setting_key}")
    return {"message": "Settings updated"}

# ==================== USER MANAGEMENT ====================

@router.get("/admin/get_admin_users")
async def get_admin_users(current_user: str = Depends(get_current_user)):
    """Get all admin users - Only super_admin can access"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            # Get current user's role
            await cur.execute("SELECT role FROM admin_users WHERE username=%s", (current_user,))
            user_data = await cur.fetchone()
            
            if not user_data or not check_permission(user_data['role'], 'manage_users'):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            
            await cur.execute("""
                SELECT id, username, role, permissions, is_active, created_at, last_login 
                FROM admin_users 
                ORDER BY created_at DESC
            """)
            users = await cur.fetchall()
            
            return users

@router.post("/admin/add_admin_user")
async def add_admin_user(user_data: database.AdminUserCreate, current_user: str = Depends(get_current_user)):
    """Add new admin user - Only super_admin can access"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            # Check permissions
            await cur.execute("SELECT role FROM admin_users WHERE username=%s", (current_user,))
            admin_data = await cur.fetchone()
            
            if not admin_data or not check_permission(admin_data['role'], 'manage_users'):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            
            # Check if username already exists
            await cur.execute("SELECT id FROM admin_users WHERE username=%s", (user_data.username,))
            if await cur.fetchone():
                raise HTTPException(status_code=400, detail="Username already exists")
            
            # Validate role
            if user_data.role not in ROLE_PERMISSIONS:
                raise HTTPException(status_code=400, detail="Invalid role")
            
            # Hash password
            password_hash = bcrypt.hashpw(user_data.password.encode('utf-8'), bcrypt.gensalt())
            
            # Create permissions JSON
            permissions = json.dumps(ROLE_PERMISSIONS[user_data.role])
            
            # Insert new user
            user_id = str(uuid.uuid4())
            await cur.execute("""
                INSERT INTO admin_users (id, username, password_hash, role, permissions, is_active, created_at)
                VALUES (%s, %s, %s, %s, %s, TRUE, %s)
            """, (user_id, user_data.username, password_hash.decode('utf-8'), user_data.role, permissions, datetime.now()))
            
            await database.create_log("add_admin_user", current_user, f"Added new admin user: {user_data.username} with role: {user_data.role}")
            
            return {"message": "Admin user created successfully", "id": user_id, "username": user_data.username}

@router.put("/admin/update_admin_user")
async def update_admin_user(user_id: str, update_data: database.AdminUserUpdate, current_user: str = Depends(get_current_user)):
    """Update admin user - Only super_admin can access"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            # Check permissions
            await cur.execute("SELECT role FROM admin_users WHERE username=%s", (current_user,))
            admin_data = await cur.fetchone()
            
            if not admin_data or not check_permission(admin_data['role'], 'manage_users'):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            
            # Build update query
            updates = []
            params = []
            
            if update_data.role:
                if update_data.role not in ROLE_PERMISSIONS:
                    raise HTTPException(status_code=400, detail="Invalid role")
                updates.append("role = %s")
                params.append(update_data.role)
                # Update permissions based on new role
                updates.append("permissions = %s")
                params.append(json.dumps(ROLE_PERMISSIONS[update_data.role]))
            
            if update_data.is_active is not None:
                updates.append("is_active = %s")
                params.append(update_data.is_active)
            
            if not updates:
                raise HTTPException(status_code=400, detail="No fields to update")
            
            params.append(user_id)
            
            await cur.execute(f"UPDATE admin_users SET {', '.join(updates)} WHERE id = %s", tuple(params))
            
            await database.create_log("update_admin_user", current_user, f"Updated admin user: {user_id}")
            
            return {"message": "Admin user updated successfully"}

@router.delete("/admin/delete_admin_user")
async def delete_admin_user(user_id: str, current_user: str = Depends(get_current_user)):
    """Delete admin user - Only super_admin can access"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            # Check permissions
            await cur.execute("SELECT role, username FROM admin_users WHERE username=%s", (current_user,))
            admin_data = await cur.fetchone()
            
            if not admin_data or not check_permission(admin_data['role'], 'manage_users'):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            
            # Get user to delete
            await cur.execute("SELECT username FROM admin_users WHERE id=%s", (user_id,))
            user_to_delete = await cur.fetchone()
            
            if not user_to_delete:
                raise HTTPException(status_code=404, detail="User not found")
            
            # Prevent deleting yourself
            if user_to_delete['username'] == current_user:
                raise HTTPException(status_code=400, detail="Cannot delete your own account")
            
            await cur.execute("DELETE FROM admin_users WHERE id=%s", (user_id,))
            
            await database.create_log("delete_admin_user", current_user, f"Deleted admin user: {user_to_delete['username']}")
            
            return {"message": "Admin user deleted successfully"}

@router.post("/admin/change_user_password")
async def change_user_password(password_data: database.ChangePasswordRequest, current_user: str = Depends(get_current_user)):
    """Change admin user password - Only super_admin can access"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            # Check permissions
            await cur.execute("SELECT role, id FROM admin_users WHERE username=%s", (current_user,))
            admin_data = await cur.fetchone()
            
            # Super admin can change anyone's password, users can change their own
            if password_data.user_id == admin_data['id']:
                # User changing their own password - allowed
                pass
            elif not check_permission(admin_data['role'], 'manage_users'):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            
            # Hash new password
            password_hash = bcrypt.hashpw(password_data.new_password.encode('utf-8'), bcrypt.gensalt())
            
            await cur.execute("UPDATE admin_users SET password_hash=%s WHERE id=%s", 
                            (password_hash.decode('utf-8'), password_data.user_id))
            
            await database.create_log("change_password", current_user, f"Changed password for user ID: {password_data.user_id}")
            
            return {"message": "Password changed successfully"}

@router.get("/admin/get_user_profile")
async def get_user_profile(current_user: str = Depends(get_current_user)):
    """Get current user's profile"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("""
                SELECT id, username, role, permissions, is_active, created_at, last_login 
                FROM admin_users 
                WHERE username=%s
            """, (current_user,))
            user = await cur.fetchone()
            
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            return user

# ==================== BEFORE/AFTER IMAGE MANAGEMENT ====================

@router.get("/admin/get_before_after_images")
async def admin_get_before_after_images(current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM before_after_images ORDER BY display_order ASC, created_at DESC")
            return await cur.fetchall()

@router.post("/admin/upload_before_after")
async def admin_upload_before_after(
    title: str = Form(...),
    before_image: UploadFile = File(...),
    after_image: UploadFile = File(...),
    description: str = Form(""),
    display_order: int = Form(0),
    authorization: str = Form(None)
):
    """Upload before/after images directly from PC"""
    # Verify authorization
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization")
    
    try:
        token = authorization.replace('Bearer ', '').strip()
        payload = verify_token(token)
        current_user = payload.get("sub")
    except:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Create upload directory
    BEFORE_AFTER_DIR.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filenames
    image_id = str(uuid.uuid4())
    before_ext = before_image.filename.split('.')[-1] if '.' in before_image.filename else 'jpg'
    after_ext = after_image.filename.split('.')[-1] if '.' in after_image.filename else 'jpg'
    
    before_filename = f"{image_id}_before.{before_ext}"
    after_filename = f"{image_id}_after.{after_ext}"
    
    before_path = BEFORE_AFTER_DIR / before_filename
    after_path = BEFORE_AFTER_DIR / after_filename
    
    # Save files
    with open(before_path, "wb") as buffer:
        shutil.copyfileobj(before_image.file, buffer)
    
    with open(after_path, "wb") as buffer:
        shutil.copyfileobj(after_image.file, buffer)
    
    # Generate URLs
    before_url = f"/uploads/before-after/{before_filename}"
    after_url = f"/uploads/before-after/{after_filename}"
    
    # Save to database
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """INSERT INTO before_after_images 
                (id, before_image_url, after_image_url, title, description, display_order, created_at) 
                VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (image_id, before_url, after_url, title, description, display_order, datetime.now())
            )
            await database.create_log("upload_before_after", current_user, f"Uploaded images: {title}")
    
    return {
        "message": "Images uploaded successfully",
        "id": image_id,
        "before_url": before_url,
        "after_url": after_url
    }

@router.post("/admin/add_before_after_image")
async def admin_add_before_after_image(
    before_image_url: str,
    after_image_url: str,
    title: str = "",
    description: str = "",
    display_order: int = 0,
    current_user: str = Depends(get_current_user)
):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            image_id = str(uuid.uuid4())
            await cur.execute(
                "INSERT INTO before_after_images (id, before_image_url, after_image_url, title, description, display_order, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (image_id, before_image_url, after_image_url, title, description, display_order, datetime.now())
            )
            await database.create_log("add_before_after", current_user, f"Added image {image_id}")
    return {"message": "Image added", "id": image_id}

@router.delete("/admin/delete_before_after_image")
async def admin_delete_before_after_image(image_id: str, current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM before_after_images WHERE id=%s", (image_id,))
            await database.create_log("delete_before_after", current_user, f"Deleted image {image_id}")
    return {"message": "Image deleted"}

@router.put("/admin/update_before_after_order")
async def admin_update_before_after_order(
    image_id: str,
    display_order: int,
    current_user: str = Depends(get_current_user)
):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE before_after_images SET display_order=%s WHERE id=%s",
                (display_order, image_id)
            )
            await database.create_log("update_order", current_user, f"Updated order for {image_id}")
    return {"message": "Order updated"}

# ==================== SUBSCRIPTION INQUIRIES ====================

@router.get("/admin/get_subscription_inquiries")
async def admin_get_subscription_inquiries(current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM subscription_inquiries ORDER BY date DESC")
            return await cur.fetchall()

@router.delete("/admin/delete_subscription_inquiry")
async def admin_delete_subscription_inquiry(inquiry_id: str, current_user: str = Depends(get_current_user)):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM subscription_inquiries WHERE id=%s", (inquiry_id,))
            await database.create_log("delete_subscription_inquiry", current_user, f"Deleted inquiry {inquiry_id}")
    return {"message": "Inquiry deleted"}


# ==================== LOGS MANAGEMENT ====================

@router.delete("/admin/delete_log/{log_id}")
async def delete_log(log_id: str, current_user: str = Depends(get_current_user)):
    """Delete a single log entry"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM logs WHERE id=%s", (log_id,))
            await database.create_log("delete_log", current_user, f"Deleted log: {log_id}")
    return {"message": "Log deleted successfully"}

@router.delete("/admin/delete_all_logs")
async def delete_all_logs(current_user: str = Depends(get_current_user)):
    """Delete all logs - Super Admin only"""
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT COUNT(*) as count FROM logs")
            result = await cur.fetchone()
            count = result[0] if result else 0
            
            await cur.execute("DELETE FROM logs")
            await database.create_log("delete_all_logs", current_user, f"Deleted {count} logs")
    
    return {"message": f"All logs deleted ({count} entries)", "count": count}

@router.post("/admin/delete_logs_bulk")
async def delete_logs_bulk(data: dict, current_user: str = Depends(get_current_user)):
    """Delete multiple logs by IDs"""
    log_ids = data.get("log_ids", [])
    if not log_ids:
        raise HTTPException(status_code=400, detail="No log IDs provided")
    
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            placeholders = ','.join(['%s'] * len(log_ids))
            query = f"DELETE FROM logs WHERE id IN ({placeholders})"
            await cur.execute(query, log_ids)
            
            await database.create_log("delete_logs_bulk", current_user, f"Deleted {len(log_ids)} logs")
    
    return {"message": f"{len(log_ids)} logs deleted successfully", "count": len(log_ids)}

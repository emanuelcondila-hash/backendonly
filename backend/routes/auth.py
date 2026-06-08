from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime
import bcrypt
import aiomysql
from models import database
from dependencies import create_access_token, get_current_user, verify_token

router = APIRouter()

@router.post("/login", response_model=dict)
async def login(login_data: database.LoginRequest):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM admin_users WHERE username=%s", (login_data.username,))
            admin = await cur.fetchone()
            if not admin:
                raise HTTPException(status_code=401, detail="Invalid credentials")
            
            if not admin.get('is_active', True):
                raise HTTPException(status_code=401, detail="Account is disabled")
            
            if not bcrypt.checkpw(login_data.password.encode('utf-8'), admin['password_hash'].encode('utf-8')):
                raise HTTPException(status_code=401, detail="Invalid credentials")
            
            # Update last_login
            await cur.execute("UPDATE admin_users SET last_login = %s WHERE id = %s", 
                            (datetime.now(), admin['id']))
            
            access_token = create_access_token(data={"sub": login_data.username, "role": admin.get('role', 'admin')})
            await database.create_log("login", login_data.username, "Admin logged in")
            return {"access_token": access_token, "token_type": "bearer", "role": admin.get('role', 'admin')}

@router.get("/verify_token")
async def verify_token_route(current_user: str = Depends(get_current_user)):
    return {"valid": True, "username": current_user}

@router.post("/logout")
async def logout(current_user: str = Depends(get_current_user)):
    await database.create_log("logout", current_user, "Admin logged out")
    return {"message": "Logged out successfully"}

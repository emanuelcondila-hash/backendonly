# Backend Architecture - MTC Kirby System

## 📁 Structura Modulară

```
/app/backend/
├── server.py                    # FastAPI app (50 linii - minimalist)
├── config.py                    # Configurări (JWT, DB, CORS, Permissions)
├── dependencies.py              # JWT auth dependencies
├── models/
│   ├── __init__.py
│   └── database.py             # Pydantic models + DB initialization
└── routes/
    ├── __init__.py
    ├── auth.py                 # Login, logout, token verification
    ├── public.py               # Public endpoints (reviews, contact, gallery)
    └── admin.py                # Admin endpoints (users, images, stats, logs)
```

## 🎯 Beneficii

- **Cod organizat**: Fiecare modul are o responsabilitate clară
- **Ușor de întreținut**: Modificările se fac într-un singur loc
- **Scalabil**: Poți adăuga rute noi fără să modifici server.py
- **Testabil**: Fiecare modul poate fi testat independent

## 🔧 Cum funcționează

### 1. server.py
Punct de intrare minimalist care:
- Inițializează FastAPI
- Adaugă CORS middleware
- Include toate routerele
- Gestionează startup/shutdown events

### 2. config.py
Configurări centralizate:
- JWT (SECRET_KEY, ALGORITHM, EXPIRE_TIME)
- Database (host, port, user, password, db name)
- CORS origins
- Role permissions (super_admin, admin, moderator, editor)

### 3. dependencies.py
Funcții de autentificare JWT:
- `create_access_token()` - Generează token JWT
- `verify_token()` - Verifică validitatea token-ului
- `get_current_user()` - Extrage user-ul din token
- `get_current_user_simple()` - Pentru header parsing simplu

### 4. models/database.py
- **Pydantic Models**: Review, ClientRequest, ContactMessage, AdminUser, etc.
- **DB Functions**: init_db(), close_db(), create_log()
- **Connection Pool**: Gestionează conexiunile MySQL

### 5. routes/
#### auth.py (Autentificare)
- POST `/api/login` - Login admin
- GET `/api/verify_token` - Verificare token
- POST `/api/logout` - Logout

#### public.py (Public APIs)
- GET `/api/get_reviews` - Recenzii aprobate
- POST `/api/add_review` - Adaugă recenzie
- POST `/api/add_contact_message` - Mesaj contact
- GET `/api/get_before_after_images` - Galerie
- GET `/api/get_settings` - Setări publice

#### admin.py (Admin APIs)
- GET `/api/admin/stats` - Statistici dashboard
- GET `/api/admin/get_reviews` - Toate recenziile
- POST `/api/admin/approve_review` - Aprobă recenzie
- GET `/api/admin/get_admin_users` - Lista administratori
- POST `/api/admin/add_admin_user` - Adaugă admin
- POST `/api/admin/upload_before_after` - Upload imagini
- ... și multe altele

## 🚀 Cum se adaugă o rută nouă?

### Exemplu: Adăugare endpoint pentru Newsletter

1. **Creează modelul în `models/database.py`:**
```python
class NewsletterSubscription(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    subscribed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

2. **Adaugă ruta în `routes/public.py`:**
```python
@router.post("/subscribe_newsletter")
async def subscribe_newsletter(email: str):
    async with database.db_pool.acquire() as conn:
        async with conn.cursor() as cur:
            sub_id = str(uuid.uuid4())
            await cur.execute(
                "INSERT INTO newsletter_subscribers (id, email, subscribed_at) VALUES (%s, %s, %s)",
                (sub_id, email, datetime.now())
            )
    return {"message": "Subscribed successfully!"}
```

3. **Gata!** Nu trebuie să modifici `server.py` - router-ul este deja inclus.

## 📊 Statistici

- **Înainte**: server.py = 867 linii (monolitic)
- **Acum**: server.py = 50 linii + 5 module specializate
- **Reducere**: 94% mai mic fișierul principal

## ✅ Testat

- ✅ Login & Auth funcționează
- ✅ API-uri publice (reviews, contact, gallery)
- ✅ API-uri admin (stats, users, images)
- ✅ Frontend se conectează perfect
- ✅ Toate funcționalitățile existente păstrate

---

**Data refactorizării**: 06.06.2026  
**Agent**: E1 Emergent AI

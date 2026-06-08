from fastapi import FastAPI, APIRouter
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
import logging
from pathlib import Path

from config import CORS_ORIGINS
from models.database import init_db, close_db, db_pool
from routes import auth, public, admin

# Initialize FastAPI app
app = FastAPI(title="MTC Kirby System API")
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for uploads (for localhost development)
uploads_dir = Path(__file__).parent.parent / "frontend" / "public" / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")
logger.info(f"Uploads directory mounted at: {uploads_dir}")

# Root endpoint
@api_router.get("/")
async def root():
    return {"message": "MTC Kirby System API", "status": "active"}

# Include routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(public.router, tags=["Public"])
api_router.include_router(admin.router, tags=["Admin"])

# Register main API router
app.include_router(api_router)

# Startup event
@app.on_event("startup")
async def startup_event():
    await init_db()
    logger.info("MTC Kirby System API started with MySQL")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    await close_db()
    logger.info("Database connection closed")

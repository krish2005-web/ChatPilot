from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logger import get_logger, setup_logging
from app.db.database import get_db
from app.v1.auth import router as auth_router
from app.v1.chats import router as chat_router
from app.v1.documents import router as document_router
from app.v1.web import router as web_router

setup_logging()
logger = get_logger(__name__)

app = FastAPI(title="ChatPilot API")

allowed_origins = [
    origin.strip()
    for origin in settings.frontend_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PROJECT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_DIR / "frontend"
FRONTEND_STATIC_DIR = FRONTEND_DIR / "static"

if FRONTEND_STATIC_DIR.exists() and (FRONTEND_DIR / "index.html").exists():
    app.mount(
        "/static",
        StaticFiles(directory=FRONTEND_STATIC_DIR),
        name="static",
    )

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(FRONTEND_DIR / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def home():
        return {"app": "ChatPilot API", "status": "running"}


@app.get("/health")
def health():
    return {"status": "healthy", "app": "ChatPilot"}


@app.get("/health/db")
def database_health(db: Session = Depends(get_db)):

    db.execute(text("SELECT 1"))

    tables = db.execute(text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """)).scalars().all()

    migration = db.execute(text("""
        SELECT version_num
        FROM public.alembic_version
        LIMIT 1
    """)).scalar_one_or_none()

    return {
        "database": "connected",
        "tables": tables,
        "migration": migration
    }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled error | Method: %s | Path: %s",
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


app.include_router(auth_router)
app.include_router(document_router)
app.include_router(web_router)
app.include_router(chat_router)

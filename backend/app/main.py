"""Main FastAPI application — AI效率工具箱."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.core.database import init_db
from app.core.security import hash_password
from app.api.auth import router as auth_router
from app.api.tools import router as tools_router
from app.api.admin import router as admin_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init DB and create default admin."""
    await init_db()

    # Create default admin if not exists
    from app.core.database import async_session
    from sqlalchemy import select
    from app.models.user import User

    async with async_session() as db:
        result = await db.execute(select(User).where(User.username == settings.ADMIN_USERNAME))
        if not result.scalar_one_or_none():
            admin = User(
                username=settings.ADMIN_USERNAME,
                hashed_password=hash_password(settings.ADMIN_PASSWORD),
                display_name="管理员",
                is_admin=True,
            )
            db.add(admin)
            await db.commit()
            print(f"✅ 默认管理员账户已创建: {settings.ADMIN_USERNAME}")

    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(auth_router)
app.include_router(tools_router)
app.include_router(admin_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


@app.get("/api/models")
async def available_models():
    """List available models for the frontend to display."""
    return {
        "provider": "阿里云千问 (DashScope)",
        "models": ["qwen-max", "qwen-plus", "qwen-turbo", "qwen-long"],
        "default_model": settings.DEFAULT_MODEL,
        "base_url": settings.CUSTOM_BASE_URL,
    }

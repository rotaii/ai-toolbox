"""Authentication API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.core.security import verify_password, hash_password, create_access_token, decode_access_token
from app.models.user import User, UserAPIKey

router = APIRouter(prefix="/api/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


class RegisterRequest(BaseModel):
    username: str
    password: str
    display_name: str = ""


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    display_name: str
    is_admin: bool


class APIKeyRequest(BaseModel):
    provider: str           # openai, anthropic, custom
    api_key: str
    base_url: str = ""
    model_name: str = ""
    is_default: bool = False


class APIKeyResponse(BaseModel):
    id: int
    provider: str
    api_key_masked: str
    base_url: str
    model_name: str
    is_default: bool

    class Config:
        from_attributes = True


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="无效的认证令牌")
    username = payload.get("sub")
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="用户不存在或已禁用")
    return user


@router.post("/register", response_model=LoginResponse)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.username == req.username))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用户名已存在")

    user = User(
        username=req.username,
        hashed_password=hash_password(req.password),
        display_name=req.display_name or req.username,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token({"sub": user.username})
    return LoginResponse(
        access_token=token,
        username=user.username,
        display_name=user.display_name,
        is_admin=user.is_admin,
    )


@router.post("/login", response_model=LoginResponse)
async def login(form: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == form.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账户已禁用")

    token = create_access_token({"sub": user.username})
    return LoginResponse(
        access_token=token,
        username=user.username,
        display_name=user.display_name,
        is_admin=user.is_admin,
    )


@router.get("/me")
async def get_me(user: User = Depends(get_current_user)):
    return {
        "username": user.username,
        "display_name": user.display_name,
        "is_admin": user.is_admin,
    }


# ---- API Key management ----

@router.get("/api-keys", response_model=list[APIKeyResponse])
async def list_api_keys(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(UserAPIKey).where(UserAPIKey.user_id == user.id))
    keys = result.scalars().all()
    return [
        APIKeyResponse(
            id=k.id,
            provider=k.provider,
            api_key_masked=k.api_key[:8] + "****" + k.api_key[-4:] if len(k.api_key) > 12 else "****",
            base_url=k.base_url,
            model_name=k.model_name,
            is_default=k.is_default,
        )
        for k in keys
    ]


@router.post("/api-keys", response_model=dict)
async def add_api_key(req: APIKeyRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # If setting as default, unset others
    if req.is_default:
        result = await db.execute(
            select(UserAPIKey).where(UserAPIKey.user_id == user.id, UserAPIKey.provider == req.provider)
        )
        for k in result.scalars().all():
            k.is_default = False

    key = UserAPIKey(
        user_id=user.id,
        provider=req.provider,
        api_key=req.api_key,
        base_url=req.base_url,
        model_name=req.model_name,
        is_default=req.is_default,
    )
    db.add(key)
    await db.commit()
    return {"message": "API Key 添加成功", "id": key.id}


@router.delete("/api-keys/{key_id}")
async def delete_api_key(key_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(UserAPIKey).where(UserAPIKey.id == key_id, UserAPIKey.user_id == user.id))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="API Key不存在")
    await db.delete(key)
    await db.commit()
    return {"message": "已删除"}

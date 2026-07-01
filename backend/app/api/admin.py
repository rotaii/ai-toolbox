"""Admin API routes — usage statistics and user management."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone, timedelta

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.models.usage import UsageLog

router = APIRouter(prefix="/api/admin", tags=["admin"])


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user


@router.get("/usage/summary")
async def usage_summary(
    days: int = 30,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Overall usage statistics for the last N days."""
    since = datetime.now(timezone.utc) - timedelta(days=days)

    # Total stats
    result = await db.execute(
        select(
            func.count(UsageLog.id).label("total_calls"),
            func.sum(UsageLog.total_tokens).label("total_tokens"),
            func.sum(UsageLog.cost_estimate).label("total_cost"),
            func.avg(UsageLog.latency_ms).label("avg_latency"),
        ).where(UsageLog.created_at >= since)
    )
    row = result.one()

    # By tool
    tool_result = await db.execute(
        select(
            UsageLog.tool_name,
            func.count(UsageLog.id).label("calls"),
            func.sum(UsageLog.total_tokens).label("tokens"),
            func.sum(UsageLog.cost_estimate).label("cost"),
        ).where(UsageLog.created_at >= since).group_by(UsageLog.tool_name)
    )
    by_tool = [
        {"tool": r.tool_name, "calls": r.calls, "tokens": r.tokens or 0, "cost": round(r.cost or 0, 4)}
        for r in tool_result.all()
    ]

    # By user
    user_result = await db.execute(
        select(
            User.username,
            func.count(UsageLog.id).label("calls"),
            func.sum(UsageLog.total_tokens).label("tokens"),
            func.sum(UsageLog.cost_estimate).label("cost"),
        ).join(User, UsageLog.user_id == User.id)
        .where(UsageLog.created_at >= since)
        .group_by(User.username)
    )
    by_user = [
        {"username": r.username, "calls": r.calls, "tokens": r.tokens or 0, "cost": round(r.cost or 0, 4)}
        for r in user_result.all()
    ]

    return {
        "period_days": days,
        "total_calls": row.total_calls or 0,
        "total_tokens": row.total_tokens or 0,
        "total_cost_usd": round(row.total_cost or 0, 4),
        "avg_latency_ms": int(row.avg_latency or 0),
        "by_tool": by_tool,
        "by_user": by_user,
    }


@router.get("/usage/recent")
async def usage_recent(
    limit: int = 50,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Recent usage logs."""
    result = await db.execute(
        select(UsageLog).order_by(UsageLog.created_at.desc()).limit(limit)
    )
    logs = result.scalars().all()
    return [
        {
            "id": l.id,
            "tool": l.tool_name,
            "model": l.model_name,
            "tokens": l.total_tokens,
            "cost": round(l.cost_estimate, 4),
            "latency_ms": l.latency_ms,
            "status": l.status,
            "input_preview": l.input_preview,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]


@router.get("/users")
async def list_users(
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "display_name": u.display_name,
            "is_active": u.is_active,
            "is_admin": u.is_admin,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]


class UserUpdate(BaseModel):
    is_active: Optional[bool] = None
    is_admin: Optional[bool] = None


@router.patch("/users/{user_id}")
async def update_user(
    user_id: int,
    req: UserUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")

    if req.is_active is not None:
        target.is_active = req.is_active
    if req.is_admin is not None:
        target.is_admin = req.is_admin
    await db.commit()
    return {"message": "更新成功"}

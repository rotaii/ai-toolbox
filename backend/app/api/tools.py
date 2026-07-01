"""Tools API routes — meeting, email, data clean, FAQ."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import traceback

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User, UserAPIKey
from app.models.usage import UsageLog
from app.services.llm_service import LLMService
from app.tools.meeting_notes import process_meeting_notes
from app.tools.email_generator import generate_email
from app.tools.data_cleaner import process_data_cleaning
from app.tools.faq_reply import generate_faq_reply

router = APIRouter(prefix="/api/tools", tags=["tools"])


async def log_usage(db: AsyncSession, user_id: int, tool: str, llm_resp, input_preview: str, status: str = "success", error: str = ""):
    log = UsageLog(
        user_id=user_id,
        tool_name=tool,
        provider=llm_resp.provider if llm_resp else "unknown",
        model_name=llm_resp.model if llm_resp else "unknown",
        prompt_tokens=llm_resp.prompt_tokens if llm_resp else 0,
        completion_tokens=llm_resp.completion_tokens if llm_resp else 0,
        total_tokens=llm_resp.total_tokens if llm_resp else 0,
        cost_estimate=LLMService._estimate_cost(
            llm_resp.model if llm_resp else "",
            llm_resp.prompt_tokens if llm_resp else 0,
            llm_resp.completion_tokens if llm_resp else 0,
        ) if llm_resp else 0,
        latency_ms=llm_resp.latency_ms if llm_resp else 0,
        input_preview=input_preview[:200],
        status=status,
        error_message=error,
    )
    db.add(log)
    await db.commit()


# ==================== 会议纪要 ====================

class MeetingRequest(BaseModel):
    transcript: str
    model: Optional[str] = None


@router.post("/meeting")
async def meeting_notes(req: MeetingRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        resp = await process_meeting_notes(transcript=req.transcript, model=req.model)
        await log_usage(db, user.id, "meeting", resp, req.transcript)
        return {"result": resp.content, "usage": {"tokens": resp.total_tokens, "latency_ms": resp.latency_ms, "model": resp.model}}
    except Exception as e:
        traceback.print_exc()
        await log_usage(db, user.id, "meeting", None, req.transcript, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 邮件生成 ====================

class EmailRequest(BaseModel):
    keywords: str
    recipient: str = ""
    language: str = "中文"
    tone: str = ""
    model: Optional[str] = None


@router.post("/email")
async def email_generator(req: EmailRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        resp = await generate_email(keywords=req.keywords, recipient=req.recipient, language=req.language, tone=req.tone, model=req.model)
        await log_usage(db, user.id, "email", resp, req.keywords)
        return {"result": resp.content, "usage": {"tokens": resp.total_tokens, "latency_ms": resp.latency_ms, "model": resp.model}}
    except Exception as e:
        traceback.print_exc()
        await log_usage(db, user.id, "email", None, req.keywords, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 数据清洗 ====================

@router.post("/data-clean")
async def data_cleaner(file: UploadFile = File(...), model: Optional[str] = Form(None), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="请上传CSV文件")
    try:
        content = await file.read()
        llm_resp, df = await process_data_cleaning(file_content=content, filename=file.filename, model=model)
        await log_usage(db, user.id, "data_clean", llm_resp, file.filename)
        return {"result": llm_resp.content, "data_preview": df.head(10).to_dict(orient="records"), "row_count": len(df), "col_count": len(df.columns), "usage": {"tokens": llm_resp.total_tokens, "latency_ms": llm_resp.latency_ms, "model": llm_resp.model}}
    except Exception as e:
        traceback.print_exc()
        await log_usage(db, user.id, "data_clean", None, file.filename, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ==================== FAQ回复 ====================

class FAQRequest(BaseModel):
    question: str
    knowledge_base: Optional[list[dict]] = None
    model: Optional[str] = None


@router.post("/faq")
async def faq_reply(req: FAQRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        resp = await generate_faq_reply(question=req.question, knowledge_base=req.knowledge_base, model=req.model)
        await log_usage(db, user.id, "faq", resp, req.question)
        return {"result": resp.content, "usage": {"tokens": resp.total_tokens, "latency_ms": resp.latency_ms, "model": resp.model}}
    except Exception as e:
        traceback.print_exc()
        await log_usage(db, user.id, "faq", None, req.question, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))

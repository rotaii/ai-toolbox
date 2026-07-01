"""Email generator tool."""
from app.services.llm_service import LLMService, LLMResponse
from app.services.prompt_loader import load_template


async def generate_email(keywords: str, recipient: str = "", language: str = "中文", tone: str = "", model: str = None) -> LLMResponse:
    if not keywords.strip():
        raise ValueError("邮件关键词不能为空")
    prompt = load_template("email", keywords=keywords, recipient=recipient, language=language, tone=tone)
    return await LLMService.call(
        prompt=prompt,
        system="你是一个资深的商务邮件撰写专家，精通各类商务场景的邮件写作。",
        model=model,
    )

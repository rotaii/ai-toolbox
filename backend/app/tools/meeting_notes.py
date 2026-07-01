"""Meeting notes tool."""
from app.services.llm_service import LLMService, LLMResponse
from app.services.prompt_loader import load_template


async def process_meeting_notes(transcript: str, model: str = None) -> LLMResponse:
    if not transcript.strip():
        raise ValueError("会议转录内容不能为空")
    if len(transcript) > 50000:
        transcript = transcript[:50000] + "\n\n[...内容过长已截断...]"
    prompt = load_template("meeting", transcript=transcript)
    return await LLMService.call(
        prompt=prompt,
        system="你是一个专业的会议纪要整理助手，擅长从非结构化文本中提取结构化信息。",
        model=model,
    )

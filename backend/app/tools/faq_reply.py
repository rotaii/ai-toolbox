"""FAQ smart reply tool."""
from typing import Optional
from app.services.llm_service import LLMService, LLMResponse
from app.services.prompt_loader import load_template

DEFAULT_KB = [
    {"q": "退货政策是什么？", "a": "自收到商品之日起7天内，商品未使用且包装完好的情况下可申请无理由退换货。"},
    {"q": "如何联系客服？", "a": "您可以通过在线客服、电话400-XXX-XXXX或邮件support@example.com联系我们，工作时间为周一至周五9:00-18:00。"},
    {"q": "发票如何开具？", "a": "下单时选择'需要发票'选项，电子发票将在订单完成后48小时内发送至您的邮箱。"},
    {"q": "物流多久能到？", "a": "标准配送3-5个工作日，加急配送1-2个工作日。偏远地区可能需要额外1-2天。"},
    {"q": "如何修改订单？", "a": "订单发货前可联系客服修改收货地址或商品数量。已发货的订单无法修改，需走退换货流程。"},
]


async def generate_faq_reply(question: str, knowledge_base: Optional[list[dict]] = None, model: str = None) -> LLMResponse:
    if not question.strip():
        raise ValueError("客户问题不能为空")
    kb = knowledge_base if knowledge_base else DEFAULT_KB
    prompt = load_template("faq", question=question, knowledge_base=kb)
    return await LLMService.call(
        prompt=prompt,
        system="你是一个专业的客户服务回复助手。请基于知识库内容生成准确、友好的回复。",
        model=model,
    )

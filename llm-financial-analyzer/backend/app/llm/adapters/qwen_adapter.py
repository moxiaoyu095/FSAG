import logging
from openai import AsyncOpenAI
from .base_adapter import BaseLLMAdapter

logger = logging.getLogger(__name__)

# 通义千问通过 DashScope 提供 OpenAI 兼容接口
_DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


class QwenAdapter(BaseLLMAdapter):
    """阿里云通义千问适配器（DashScope OpenAI 兼容模式）

    支持的模型（model 参数）：
        qwen-max            — 旗舰级，能力最强
        qwen-plus           — 均衡型
        qwen-turbo          — 快速响应，成本较低
        qwen-long           — 超长上下文（百万 tokens）
        qwen2.5-72b-instruct — 开源版大参数量
        qwen2.5-7b-instruct  — 轻量级开源版

    参考文档：https://help.aliyun.com/zh/model-studio/developer-reference/use-qwen-by-calling-api
    """

    def __init__(self, api_key: str, model: str = "qwen-max"):
        self.model = model
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=_DASHSCOPE_BASE_URL,
        )

    async def analyze(self, report_text: str, prompt: str) -> dict:
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": report_text},
                ],
                temperature=0.3,
                max_tokens=2048,
            )
            text = response.choices[0].message.content or ""
            return {
                "summary": text,
                "sentiment": self._parse_sentiment(text),
                "confidence": self._parse_confidence(text),
                "model": self.model,
                "provider": "qwen",
            }
        except Exception as exc:
            logger.error("Qwen analyze failed: %s", exc)
            raise

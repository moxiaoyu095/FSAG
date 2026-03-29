import logging
from openai import AsyncOpenAI
from .base_adapter import BaseLLMAdapter

logger = logging.getLogger(__name__)

_DEEPSEEK_BASE_URL = "https://api.deepseek.com"


class DeepSeekAdapter(BaseLLMAdapter):
    """DeepSeek 适配器（OpenAI 兼容接口）

    支持的模型（model 参数）：
        deepseek-chat      — DeepSeek-V3，通用对话旗舰
        deepseek-reasoner  — DeepSeek-R1，深度推理模型

    参考文档：https://platform.deepseek.com/api-docs/
    """

    def __init__(self, api_key: str, model: str = "deepseek-chat"):
        self.model = model
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=_DEEPSEEK_BASE_URL,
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
                "provider": "deepseek",
            }
        except Exception as exc:
            logger.error("DeepSeek analyze failed: %s", exc)
            raise

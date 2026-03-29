import logging
from openai import AsyncOpenAI
from .base_adapter import BaseLLMAdapter

logger = logging.getLogger(__name__)


class OpenAIAdapter(BaseLLMAdapter):
    """OpenAI GPT 系列模型适配器（支持 gpt-4o、gpt-4-turbo 等）"""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.model = model
        self.client = AsyncOpenAI(api_key=api_key)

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
                "provider": "openai",
            }
        except Exception as exc:
            logger.error("OpenAI analyze failed: %s", exc)
            raise

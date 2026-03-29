import logging
import anthropic
from .base_adapter import BaseLLMAdapter

logger = logging.getLogger(__name__)


class AnthropicAdapter(BaseLLMAdapter):
    """Anthropic Claude 系列模型适配器（支持 claude-3-5-sonnet 等）"""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        self.model = model
        self.client = anthropic.AsyncAnthropic(api_key=api_key)

    async def analyze(self, report_text: str, prompt: str) -> dict:
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                system=prompt,
                messages=[{"role": "user", "content": report_text}],
            )
            text = response.content[0].text if response.content else ""
            return {
                "summary": text,
                "sentiment": self._parse_sentiment(text),
                "confidence": self._parse_confidence(text),
                "model": self.model,
                "provider": "anthropic",
            }
        except Exception as exc:
            logger.error("Anthropic analyze failed: %s", exc)
            raise

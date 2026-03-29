import logging
import google.generativeai as genai
from .base_adapter import BaseLLMAdapter

logger = logging.getLogger(__name__)


class GeminiAdapter(BaseLLMAdapter):
    """Google Gemini 系列模型适配器（支持 gemini-1.5-pro 等）"""

    def __init__(self, api_key: str, model: str = "gemini-1.5-pro"):
        self.model = model
        genai.configure(api_key=api_key)
        self._model_instance = genai.GenerativeModel(
            model_name=model,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,
                max_output_tokens=2048,
            ),
        )

    async def analyze(self, report_text: str, prompt: str) -> dict:
        try:
            full_prompt = f"{prompt}\n\n{report_text}"
            response = await self._model_instance.generate_content_async(full_prompt)
            text = response.text or ""
            return {
                "summary": text,
                "sentiment": self._parse_sentiment(text),
                "confidence": self._parse_confidence(text),
                "model": self.model,
                "provider": "gemini",
            }
        except Exception as exc:
            logger.error("Gemini analyze failed: %s", exc)
            raise

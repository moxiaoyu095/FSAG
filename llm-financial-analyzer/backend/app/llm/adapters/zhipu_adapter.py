import logging
from zhipuai import ZhipuAI
from .base_adapter import BaseLLMAdapter

logger = logging.getLogger(__name__)


class ZhipuAdapter(BaseLLMAdapter):
    """智谱 AI GLM 系列模型适配器

    支持的模型（model 参数）：
        glm-4-plus        — 旗舰版，综合能力最强
        glm-4             — 标准版
        glm-4-flash       — 极速轻量版，免费额度
        glm-4-air         — 高性价比版本
        glm-4-long        — 超长上下文（1M tokens）

    参考文档：https://bigmodel.cn/dev/api/normal-model/glm-4
    """

    def __init__(self, api_key: str, model: str = "glm-4-plus"):
        self.model = model
        # ZhipuAI SDK 暂不提供异步客户端，在线程池中执行
        self.client = ZhipuAI(api_key=api_key)

    async def analyze(self, report_text: str, prompt: str) -> dict:
        import asyncio

        loop = asyncio.get_event_loop()
        try:
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": report_text},
                    ],
                    temperature=0.3,
                    max_tokens=2048,
                ),
            )
            text = response.choices[0].message.content or ""
            return {
                "summary": text,
                "sentiment": self._parse_sentiment(text),
                "confidence": self._parse_confidence(text),
                "model": self.model,
                "provider": "zhipu",
            }
        except Exception as exc:
            logger.error("Zhipu analyze failed: %s", exc)
            raise

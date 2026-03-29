import logging
import httpx
from .base_adapter import BaseLLMAdapter

logger = logging.getLogger(__name__)

_ERNIE_CHAT_URL = (
    "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/{endpoint}"
)
_TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"

# 模型名称 -> API endpoint 映射
_MODEL_ENDPOINTS: dict[str, str] = {
    "ernie-4.0-8k":       "ernie-4.0-8k",
    "ernie-4.0-turbo-8k": "ernie-4.0-turbo-8k",
    "ernie-3.5-8k":       "ernie-3.5-8k",
    "ernie-speed-128k":   "ernie-speed-128k",
    "ernie-lite-8k":      "ernie-lite-8k",
}


class ErnieAdapter(BaseLLMAdapter):
    """百度文心一言（ERNIE Bot）适配器

    支持的模型（model 参数）：
        ernie-4.0-8k        — 旗舰版 ERNIE 4.0
        ernie-4.0-turbo-8k  — 4.0 快速版
        ernie-3.5-8k        — 3.5 标准版
        ernie-speed-128k    — 高速轻量，长上下文
        ernie-lite-8k       — 经济版

    需要提供百度智能云的 API Key 和 Secret Key：
        https://console.bce.baidu.com/qianfan/ais/console/applicationConsole/application

    参考文档：https://cloud.baidu.com/doc/WENXINWORKSHOP/s/Nlks5zkzu
    """

    def __init__(
        self,
        api_key: str,
        secret_key: str,
        model: str = "ernie-4.0-8k",
    ):
        self.api_key = api_key
        self.secret_key = secret_key
        self.model = model
        self._access_token: str | None = None

    async def _get_access_token(self) -> str:
        """获取百度 OAuth2 access_token（有效期 30 天，此处每次请求均刷新，
        生产环境建议缓存并在过期前刷新）"""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                _TOKEN_URL,
                params={
                    "grant_type": "client_credentials",
                    "client_id": self.api_key,
                    "client_secret": self.secret_key,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                raise ValueError(f"Ernie token error: {data}")
            return data["access_token"]

    async def analyze(self, report_text: str, prompt: str) -> dict:
        try:
            token = await self._get_access_token()
            endpoint = _MODEL_ENDPOINTS.get(self.model, self.model)
            url = _ERNIE_CHAT_URL.format(endpoint=endpoint)

            payload = {
                "messages": [
                    {"role": "user", "content": f"{prompt}\n\n{report_text}"},
                ],
                "temperature": 0.3,
                "max_output_tokens": 2048,
            }

            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(
                    url,
                    params={"access_token": token},
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()

            if "error_code" in data:
                raise ValueError(f"Ernie API error: {data}")

            text = data.get("result", "")
            return {
                "summary": text,
                "sentiment": self._parse_sentiment(text),
                "confidence": self._parse_confidence(text),
                "model": self.model,
                "provider": "ernie",
            }
        except Exception as exc:
            logger.error("Ernie analyze failed: %s", exc)
            raise

"""
LLM 结果聚合器

负责根据配置初始化各 LLM 适配器，并发执行分析请求，
对多个模型的结论进行加权投票，生成综合结论。
"""
import asyncio
import logging
from typing import Optional

from app.core.config import settings
from .adapters.base_adapter import BaseLLMAdapter
from .adapters.openai_adapter import OpenAIAdapter
from .adapters.anthropic_adapter import AnthropicAdapter
from .adapters.gemini_adapter import GeminiAdapter
from .adapters.qwen_adapter import QwenAdapter
from .adapters.deepseek_adapter import DeepSeekAdapter
from .adapters.zhipu_adapter import ZhipuAdapter
from .adapters.ernie_adapter import ErnieAdapter

logger = logging.getLogger(__name__)

# 情感标签权重（bullish=1, neutral=0, bearish=-1）
_SENTIMENT_WEIGHT = {"bullish": 1, "neutral": 0, "bearish": -1}


def _build_adapters() -> dict[str, BaseLLMAdapter]:
    """根据环境变量中配置的 API Key 自动注册可用适配器"""
    adapters: dict[str, BaseLLMAdapter] = {}

    if settings.OPENAI_API_KEY:
        adapters["openai"] = OpenAIAdapter(
            api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
        )

    if settings.ANTHROPIC_API_KEY:
        adapters["anthropic"] = AnthropicAdapter(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.ANTHROPIC_MODEL,
        )

    if settings.GEMINI_API_KEY:
        adapters["gemini"] = GeminiAdapter(
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
        )

    if settings.QWEN_API_KEY:
        adapters["qwen"] = QwenAdapter(
            api_key=settings.QWEN_API_KEY,
            model=settings.QWEN_MODEL,
        )

    if settings.DEEPSEEK_API_KEY:
        adapters["deepseek"] = DeepSeekAdapter(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.DEEPSEEK_MODEL,
        )

    if settings.ZHIPU_API_KEY:
        adapters["zhipu"] = ZhipuAdapter(
            api_key=settings.ZHIPU_API_KEY,
            model=settings.ZHIPU_MODEL,
        )

    if settings.ERNIE_API_KEY and settings.ERNIE_SECRET_KEY:
        adapters["ernie"] = ErnieAdapter(
            api_key=settings.ERNIE_API_KEY,
            secret_key=settings.ERNIE_SECRET_KEY,
            model=settings.ERNIE_MODEL,
        )

    if not adapters:
        raise RuntimeError("未配置任何 LLM API Key，请至少在 .env 中配置一个模型密钥。")

    return adapters


# 模块级单例，应用启动时构建一次
_ADAPTERS: Optional[dict[str, BaseLLMAdapter]] = None


def get_adapters() -> dict[str, BaseLLMAdapter]:
    global _ADAPTERS
    if _ADAPTERS is None:
        _ADAPTERS = _build_adapters()
    return _ADAPTERS


async def run_analysis(
    report_text: str,
    prompt: str,
    requested_models: Optional[list[str]] = None,
) -> dict:
    """
    并发调用所有（或指定的）LLM 模型进行分析，并返回聚合结论。

    Args:
        report_text:       财务报告原文
        prompt:            分析提示词
        requested_models:  指定模型列表（None 表示调用全部已注册模型）

    Returns:
        {
            "results": { provider: {summary, sentiment, confidence, model} },
            "aggregated_conclusion": {
                "majority_sentiment": str,
                "agreement_rate": float,
                "final_summary": str,
                "participating_models": list[str],
            }
        }
    """
    adapters = get_adapters()

    # 过滤出本次请求需要的模型
    if requested_models:
        targets = {k: v for k, v in adapters.items() if k in requested_models}
        if not targets:
            raise ValueError(
                f"请求的模型 {requested_models} 均未配置，可用模型: {list(adapters.keys())}"
            )
    else:
        targets = adapters

    # 并发执行
    async def _safe_analyze(name: str, adapter: BaseLLMAdapter) -> tuple[str, dict | None]:
        try:
            result = await adapter.analyze(report_text, prompt)
            return name, result
        except Exception as exc:
            logger.warning("模型 %s 分析失败，跳过: %s", name, exc)
            return name, None

    tasks = [_safe_analyze(name, adapter) for name, adapter in targets.items()]
    raw_results = await asyncio.gather(*tasks)

    results: dict[str, dict] = {
        name: res for name, res in raw_results if res is not None
    }

    if not results:
        raise RuntimeError("所有 LLM 模型均调用失败，请检查 API Key 及网络连接。")

    aggregated = _aggregate(results)
    return {"results": results, "aggregated_conclusion": aggregated}


def _aggregate(results: dict[str, dict]) -> dict:
    """加权投票聚合"""
    total_weight = 0.0
    weighted_score = 0.0
    summaries: list[str] = []

    for provider, res in results.items():
        confidence = float(res.get("confidence", 0.6))
        sentiment = res.get("sentiment", "neutral")
        weight = _SENTIMENT_WEIGHT.get(sentiment, 0) * confidence
        weighted_score += weight
        total_weight += confidence
        summaries.append(f"[{provider}] {res.get('summary', '')[:200]}")

    avg_score = weighted_score / total_weight if total_weight else 0

    if avg_score > 0.15:
        majority_sentiment = "bullish"
    elif avg_score < -0.15:
        majority_sentiment = "bearish"
    else:
        majority_sentiment = "neutral"

    # 计算一致率：与多数意见相同的模型占比
    agree_count = sum(
        1 for res in results.values()
        if res.get("sentiment") == majority_sentiment
    )
    agreement_rate = round(agree_count / len(results), 2)

    final_summary = (
        f"基于 {len(results)} 个模型的分析，综合情感倾向为【{majority_sentiment}】"
        f"（一致率 {agreement_rate * 100:.0f}%）。\n\n"
        + "\n\n".join(summaries)
    )

    return {
        "majority_sentiment": majority_sentiment,
        "agreement_rate": agreement_rate,
        "final_summary": final_summary,
        "participating_models": list(results.keys()),
    }

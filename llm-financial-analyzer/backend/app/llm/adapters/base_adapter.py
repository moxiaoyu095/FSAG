from abc import ABC, abstractmethod
import re


class BaseLLMAdapter(ABC):
    """所有 LLM 适配器的抽象基类"""

    @abstractmethod
    async def analyze(self, report_text: str, prompt: str) -> dict:
        """
        分析财务报告文本。

        Args:
            report_text: 财务报告原文
            prompt: 分析提示词模板

        Returns:
            dict 包含以下字段:
                summary (str): 分析摘要
                sentiment (str): 'bullish' | 'neutral' | 'bearish'
                confidence (float): 置信度 0.0 ~ 1.0
                details (dict): 各维度详细分析（可选）
        """

    def _parse_sentiment(self, text: str) -> str:
        """从模型响应文本中提取情感倾向"""
        text_lower = text.lower()

        bullish_keywords = [
            "bullish", "positive", "strong", "growth", "outperform",
            "buy", "upgrade", "beat", "exceed",
            "看涨", "积极", "增长", "强劲", "超预期", "买入", "上调",
        ]
        bearish_keywords = [
            "bearish", "negative", "weak", "decline", "underperform",
            "sell", "downgrade", "miss", "below",
            "看跌", "消极", "下跌", "疲软", "低于预期", "卖出", "下调",
        ]

        bullish_score = sum(1 for kw in bullish_keywords if kw in text_lower)
        bearish_score = sum(1 for kw in bearish_keywords if kw in text_lower)

        if bullish_score > bearish_score:
            return "bullish"
        elif bearish_score > bullish_score:
            return "bearish"
        return "neutral"

    def _parse_confidence(self, text: str) -> float:
        """从模型响应文本中提取或估算置信度"""
        # 尝试匹配明确给出的置信度数字，如 "confidence: 0.85" 或 "85%"
        patterns = [
            r"confidence[:\s]+([0-9]*\.?[0-9]+)",
            r"置信度[：:\s]+([0-9]*\.?[0-9]+)",
            r"([0-9]{2,3})%",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = float(match.group(1))
                if value > 1:
                    value = value / 100
                return min(max(round(value, 2), 0.0), 1.0)

        # 无法提取时，根据情感强度给出默认值
        sentiment = self._parse_sentiment(text)
        return 0.70 if sentiment != "neutral" else 0.55

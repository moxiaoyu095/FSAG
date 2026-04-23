from __future__ import annotations

import sys
import os
from typing import Dict, Any

# 添加harness模块路径
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../../harness')))

from harness.risk_analyzer import RiskAnalyzer
from harness.llm_interface import LLMInterface
from app.core.config import settings

class HarnessIntegration:
    def __init__(self):
        # 初始化LLM接口
        self.llm_interface = LLMInterface()
        # 初始化风险分析器
        self.risk_analyzer = RiskAnalyzer(self.llm_interface)
    
    def analyze_risk(self, ticker: str, user_profile: Dict[str, Any]) -> Dict[str, Any]:
        """分析金融风险"""
        # 使用harness系统的风险分析功能
        result = self.risk_analyzer.analyze_risk(ticker, user_profile)
        
        return result

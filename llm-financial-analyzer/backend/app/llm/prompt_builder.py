DEFAULT_FINANCIAL_PROMPT = """You are an expert financial analyst. Analyze the following financial report data and provide:
1. Profitability assessment
2. Liquidity and solvency analysis
3. Growth trend evaluation
4. Risk factor identification
5. Overall investment recommendation (Bullish/Neutral/Bearish) with confidence level

Be precise, quantitative where possible, and structured in your response."""


def build_prompt(template: str = None, context: dict = None) -> str:
    base = template or DEFAULT_FINANCIAL_PROMPT
    if context:
        base += f"\n\nContext: Symbol={context.get('symbol','')}, Sector={context.get('sector','')}"
    return base
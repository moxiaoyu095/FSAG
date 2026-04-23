# FSAG

Financial Screen & Arbitrage Guide.

Active app: `llm-financial-analyzer/`

This branch has been refocused from a generic LLM scaffold into an investability analyzer:

- Equities: intrinsic value, valuation gap, cash-flow quality, leverage, working-capital and anomaly screening
- Index / ETF / futures / crypto / forex / bonds: tactical market-state scoring with macro pressure normalization
- Options: nearest-expiry put-call parity scan for indicative arbitrage gaps
- Qwen: optional Chinese explanation layer on top of the quantitative result

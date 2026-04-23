import asyncio

from app.services.explainer_service import generate_qwen_summary


def test_llm_disabled_without_key() -> None:
    result = asyncio.run(generate_qwen_summary("demo"))
    assert result["provider"] == "qwen"

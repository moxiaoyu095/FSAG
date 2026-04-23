from app.services.analysis_service import _clip, _safe_div


def test_clip_bounds() -> None:
    assert _clip(120) == 100
    assert _clip(-5) == 0


def test_safe_div() -> None:
    assert _safe_div(10, 2) == 5
    assert _safe_div(10, 0) is None

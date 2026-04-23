from app.services.vote_service import get_votes, submit_vote


def test_vote_roundtrip() -> None:
    submit_vote("AAPL", 70)
    summary = get_votes("AAPL")
    assert summary["symbol"] == "AAPL"
    assert summary["count"] >= 1

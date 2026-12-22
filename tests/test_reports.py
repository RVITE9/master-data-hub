"""The committed scorecard must match what the pipeline produces today."""

from pathlib import Path

REPORTS = Path(__file__).resolve().parent.parent / "reports"


def test_committed_scorecard_is_current(built):
    data, _ = built
    fresh = (data / "reports" / "scorecard.md").read_text(encoding="utf-8")
    assert (REPORTS / "scorecard.md").read_text(encoding="utf-8") == fresh, (
        "reports/scorecard.md is out of date: run python -m mdh.pipeline")

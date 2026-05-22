import json

from impact_agent.models import (
    AnalysisResult,
    ChangeSet,
    ImpactSignal,
    RiskAssessment,
    RiskLevel,
    SignalCategory,
)
from impact_agent.reporters.json_reporter import render_json
from impact_agent.reporters.markdown import render_markdown


def sample_result():
    changeset = ChangeSet(
        repo_path="/repo",
        base_ref="master",
        target_ref="HEAD",
        commits=[],
        changed_files=[],
        file_diffs=[],
        manual_context="coupon",
    )
    signal = ImpactSignal(
        category=SignalCategory.API,
        title="API or route code changed: internal/order/handler.go",
        evidence=["internal/order/handler.go:10: POST /orders"],
        affected_files=["internal/order/handler.go"],
        score=2,
        confidence="high",
    )
    risk = RiskAssessment(level=RiskLevel.MEDIUM, score=4, reasons=["api or route related change detected"])
    return AnalysisResult(
        changeset=changeset,
        classifications=[],
        symbols=[],
        signals=[signal],
        risk=risk,
        findings=[],
    )


def test_render_json_contains_risk_and_signals():
    rendered = render_json(sample_result())
    data = json.loads(rendered)

    assert data["risk"]["level"] == "medium"
    assert data["signals"][0]["category"] == "api"


def test_render_markdown_contains_required_sections():
    rendered = render_markdown(sample_result())

    assert "# Test Impact Assessment Report" in rendered
    assert "## 1. Summary" in rendered
    assert "## 5. Suggested Test Scope" in rendered
    assert "internal/order/handler.go:10: POST /orders" in rendered

from impact_agent.models import (
    ChangeSet,
    ChangedFile,
    FileDiff,
    ImpactFinding,
    ImpactSignal,
    RiskLevel,
    SignalCategory,
    to_jsonable,
)


def test_changeset_defaults_manual_context_to_empty_string():
    changeset = ChangeSet(
        repo_path="/repo",
        base_ref="master",
        target_ref="HEAD",
        commits=[],
        changed_files=[],
        file_diffs=[],
    )

    assert changeset.manual_context == ""


def test_impact_finding_keeps_evidence_and_confidence():
    finding = ImpactFinding(
        category=SignalCategory.API,
        title="Order create route changed",
        evidence=["internal/order/handler.go: CreateOrder"],
        confidence="high",
        affected_targets=["POST /orders"],
        risk_level=RiskLevel.HIGH,
        risk_reasons=["handler logic changed"],
        test_scope=["order creation"],
        test_points=["old clients can submit without coupon_id"],
        questions=["Should old users be blocked server-side?"],
    )

    assert finding.confidence == "high"
    assert finding.evidence == ["internal/order/handler.go: CreateOrder"]


def test_to_jsonable_serializes_nested_dataclasses_and_enums():
    signal = ImpactSignal(
        category=SignalCategory.CONFIG,
        title="Feature flag changed",
        evidence=["config/app.yaml: coupon_enabled"],
        affected_files=["config/app.yaml"],
        score=2,
        confidence="medium",
    )

    data = to_jsonable(signal)

    assert data["category"] == "config"
    assert data["score"] == 2
    assert data["confidence"] == "medium"

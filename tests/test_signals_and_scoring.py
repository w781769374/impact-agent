from impact_agent.models import ChangedFile, CodeSymbol, FileClassification, SignalCategory
from impact_agent.rules.signals import build_signals
from impact_agent.scoring.risk_scorer import score_risk


def test_build_signals_maps_roles_to_categories():
    changed_files = [
        ChangedFile(path="internal/order/handler.go", status="M", additions=5, deletions=1),
        ChangedFile(path="migrations/add_coupon.sql", status="M", additions=8, deletions=0),
        ChangedFile(path="config/app.yaml", status="M", additions=1, deletions=1),
    ]
    classifications = [
        FileClassification(path="internal/order/handler.go", language="go", role="api", is_test=False),
        FileClassification(path="migrations/add_coupon.sql", language="sql", role="db", is_test=False),
        FileClassification(path="config/app.yaml", language="yaml", role="config", is_test=False),
    ]
    symbols = [CodeSymbol(path="internal/order/handler.go", name="POST /orders", kind="route", line=10, metadata={})]

    signals = build_signals(changed_files, classifications, symbols, manual_context="coupon deduction")

    categories = {signal.category for signal in signals}
    assert SignalCategory.API in categories
    assert SignalCategory.DB in categories
    assert SignalCategory.CONFIG in categories
    assert any("POST /orders" in item for signal in signals for item in signal.evidence)


def test_score_risk_marks_db_and_api_without_tests_as_high():
    changed_files = [
        ChangedFile(path="internal/order/handler.go", status="M", additions=20, deletions=5),
        ChangedFile(path="migrations/add_coupon.sql", status="M", additions=10, deletions=0),
    ]
    classifications = [
        FileClassification(path="internal/order/handler.go", language="go", role="api", is_test=False),
        FileClassification(path="migrations/add_coupon.sql", language="sql", role="db", is_test=False),
    ]
    signals = build_signals(changed_files, classifications, [], manual_context="payment coupon")

    risk = score_risk(signals, changed_files, classifications)

    assert risk.level.value == "high"
    assert risk.score >= 6
    assert "no related test changes detected" in risk.reasons

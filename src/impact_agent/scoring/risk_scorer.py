from __future__ import annotations

from impact_agent.models import ChangedFile, FileClassification, ImpactSignal, RiskAssessment, RiskLevel, SignalCategory


CORE_CONTEXT_KEYWORDS = {"payment", "pay", "order", "coupon", "refund", "permission", "auth", "tenant"}


def score_risk(
    signals: list[ImpactSignal],
    changed_files: list[ChangedFile],
    classifications: list[FileClassification],
) -> RiskAssessment:
    score = sum(signal.score for signal in signals)
    reasons: list[str] = []

    categories = {signal.category for signal in signals}
    if SignalCategory.DB in categories:
        reasons.append("database or schema related change detected")
    if SignalCategory.API in categories:
        reasons.append("api or route related change detected")
    if SignalCategory.AUTH in categories:
        reasons.append("auth or permission related change detected")
    if SignalCategory.ASYNC_JOB in categories:
        reasons.append("async job or callback related change detected")

    non_test_changes = [item for item in classifications if not item.is_test]
    test_changes = [item for item in classifications if item.is_test]
    if non_test_changes and not test_changes:
        score += 2
        reasons.append("no related test changes detected")

    total_changed_lines = sum(item.additions + item.deletions for item in changed_files)
    if total_changed_lines >= 100:
        score += 2
        reasons.append("large diff size detected")
    elif total_changed_lines >= 50:
        score += 1
        reasons.append("medium diff size detected")

    manual_context = " ".join(item for signal in signals for item in signal.evidence if signal.affected_files == [])
    if any(keyword in manual_context.lower() for keyword in CORE_CONTEXT_KEYWORDS):
        score += 1
        reasons.append("manual context mentions core business domain")

    if all(item.is_test for item in classifications) and classifications:
        score = max(0, score - 2)
        reasons.append("only test files changed")

    if score >= 6:
        level = RiskLevel.HIGH
    elif score >= 3:
        level = RiskLevel.MEDIUM
    else:
        level = RiskLevel.LOW

    return RiskAssessment(level=level, score=score, reasons=reasons)

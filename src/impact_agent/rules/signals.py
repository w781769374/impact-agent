from __future__ import annotations

from impact_agent.models import ChangedFile, CodeSymbol, FileClassification, ImpactSignal, SignalCategory


ROLE_TO_CATEGORY = {
    "api": SignalCategory.API,
    "business": SignalCategory.BUSINESS,
    "db": SignalCategory.DB,
    "config": SignalCategory.CONFIG,
    "auth": SignalCategory.AUTH,
    "async_job": SignalCategory.ASYNC_JOB,
    "shared": SignalCategory.SHARED,
    "test": SignalCategory.TEST,
}

ROLE_SCORES = {
    SignalCategory.API: 2,
    SignalCategory.BUSINESS: 2,
    SignalCategory.DB: 3,
    SignalCategory.CONFIG: 2,
    SignalCategory.AUTH: 3,
    SignalCategory.ASYNC_JOB: 3,
    SignalCategory.SHARED: 2,
    SignalCategory.TEST: -2,
    SignalCategory.UNKNOWN: 0,
}


def build_signals(
    changed_files: list[ChangedFile],
    classifications: list[FileClassification],
    symbols: list[CodeSymbol],
    manual_context: str = "",
) -> list[ImpactSignal]:
    changed_by_path = {item.path: item for item in changed_files}
    symbols_by_path: dict[str, list[CodeSymbol]] = {}
    for symbol in symbols:
        symbols_by_path.setdefault(symbol.path, []).append(symbol)

    signals: list[ImpactSignal] = []
    for classification in classifications:
        category = ROLE_TO_CATEGORY.get(classification.role, SignalCategory.UNKNOWN)
        evidence = [classification.path]
        for symbol in symbols_by_path.get(classification.path, []):
            if symbol.kind == "route":
                evidence.append(f"{symbol.path}:{symbol.line}: {symbol.name}")
        changed = changed_by_path.get(classification.path)
        title = _title_for(category, classification.path)
        score = ROLE_SCORES.get(category, 0)
        confidence = "high" if category is not SignalCategory.UNKNOWN else "low"
        if changed and changed.additions + changed.deletions >= 50:
            evidence.append(f"{classification.path}: large diff with {changed.additions + changed.deletions} changed lines")
        signals.append(
            ImpactSignal(
                category=category,
                title=title,
                evidence=evidence,
                affected_files=[classification.path],
                score=score,
                confidence=confidence,
            )
        )

    if manual_context.strip():
        signals.append(
            ImpactSignal(
                category=SignalCategory.BUSINESS,
                title="Manual business context provided",
                evidence=[manual_context.strip()],
                affected_files=[],
                score=1,
                confidence="medium",
            )
        )

    return signals


def _title_for(category: SignalCategory, path: str) -> str:
    return {
        SignalCategory.API: "API or route code changed",
        SignalCategory.BUSINESS: "Business logic code changed",
        SignalCategory.DB: "Database or schema code changed",
        SignalCategory.CONFIG: "Config or environment behavior changed",
        SignalCategory.AUTH: "Auth or permission code changed",
        SignalCategory.ASYNC_JOB: "Async job or callback code changed",
        SignalCategory.SHARED: "Shared utility or SDK code changed",
        SignalCategory.TEST: "Test code changed",
        SignalCategory.UNKNOWN: "Unclassified file changed",
    }[category] + f": {path}"

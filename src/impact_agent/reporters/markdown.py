from __future__ import annotations

from impact_agent.models import AnalysisResult


def render_markdown(result: AnalysisResult) -> str:
    lines: list[str] = [
        "# Test Impact Assessment Report",
        "",
        "## 1. Summary",
        f"- Overall risk level: {result.risk.level.value}",
        f"- Risk score: {result.risk.score}",
        f"- Suggested testing investment: {_investment(result.risk.level.value)}",
        "",
        "## 2. Code Change Overview",
        f"- Base ref: {result.changeset.base_ref}",
        f"- Target ref: {result.changeset.target_ref}",
        f"- Changed files: {len(result.changeset.changed_files)}",
        "",
        "## Project Context",
        *_project_context_lines(result),
        "",
        "## 3. Impact Scope",
    ]
    for signal in result.signals:
        lines.append(f"- {signal.title}")
        for item in signal.evidence:
            lines.append(f"  - Evidence: {item}")

    lines.extend(["", "## 4. Risk Analysis"])
    for reason in result.risk.reasons:
        lines.append(f"- {reason}")

    lines.extend(
        [
            "",
            "## 5. Suggested Test Scope",
            "- Review affected APIs, modules, configs, data changes, async jobs, and shared utilities listed above.",
            "",
            "## 6. Core Test Points",
            "- Validate functional correctness for changed behavior.",
            "- Validate boundary, compatibility, idempotency, permission, exception, and data consistency scenarios when related signals exist.",
            "",
            "## 7. Confirmation Questions",
            "- Confirm business expectations for any low-confidence or unknown signals.",
        ]
    )
    return "\n".join(lines) + "\n"


def _investment(level: str) -> str:
    if level == "high":
        return "focused testing plus regression"
    if level == "medium":
        return "targeted testing plus selective regression"
    return "smoke verification"


def _project_context_lines(result: AnalysisResult) -> list[str]:
    if result.project_context is None:
        return ["- No project context pack loaded."]
    pack = result.project_context
    lines = [
        f"- Project: {pack.project_name}",
        f"- Important docs: {len(pack.important_docs)}",
    ]
    if pack.testing_rules:
        lines.append("- Testing rules:")
        lines.extend(f"  - {rule}" for rule in pack.testing_rules[:5])
    if pack.risk_domains:
        lines.append(f"- Risk domains: {', '.join(pack.risk_domains)}")
    return lines

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from impact_agent.models import ProjectContextPack, ProjectDocument
from impact_agent.project_context.documents import discover_project_documents


RISK_KEYWORDS = ("payment", "pay", "refund", "permission", "auth", "tenant", "order", "coupon", "data consistency")
TESTING_KEYWORDS = ("test", "testing", "regression", "compatibility", "smoke", "coverage", "rollback")
RELEASE_KEYWORDS = ("release", "branch", "merge", "deploy", "pipeline", "ci", "rollback")


def build_project_context_pack(repo_path: str | Path) -> ProjectContextPack:
    repo = Path(repo_path)
    documents = discover_project_documents(repo)
    all_text = "\n".join(document.summary for document in documents)
    return ProjectContextPack(
        project_name=repo.name,
        architecture_summary=_architecture_summary(documents),
        domain_terms=_extract_domain_terms(all_text),
        module_map=_extract_module_map(documents),
        testing_rules=_extract_lines(all_text, TESTING_KEYWORDS),
        release_rules=_extract_lines(all_text, RELEASE_KEYWORDS),
        risk_domains=_extract_risk_domains(all_text),
        important_docs=documents,
        doc_source_hashes={document.path: document.sha256 for document in documents},
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


def write_generated_context(repo_path: str | Path, pack: ProjectContextPack) -> Path:
    output_dir = Path(repo_path) / ".impact-agent" / "generated"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "project-summary.md").write_text(_render_project_summary(pack), encoding="utf-8")
    (output_dir / "module-map.md").write_text(_render_list("Module Map", pack.module_map), encoding="utf-8")
    (output_dir / "risk-knowledge.md").write_text(_render_list("Risk Knowledge", pack.risk_domains), encoding="utf-8")
    return output_dir


def _architecture_summary(documents: list[ProjectDocument]) -> str:
    if not documents:
        return "No project instruction documents discovered."
    lines = []
    for document in documents[:5]:
        if document.summary:
            lines.append(f"{document.title}: {document.summary.splitlines()[0]}")
    return "\n".join(lines)


def _extract_domain_terms(text: str) -> list[str]:
    lowered = text.lower()
    candidates = ("order", "coupon", "payment", "refund", "permission", "tenant", "client", "user")
    return [candidate for candidate in candidates if candidate in lowered]


def _extract_module_map(documents: list[ProjectDocument]) -> list[str]:
    module_lines: list[str] = []
    for document in documents:
        for line in document.summary.splitlines():
            lowered = line.lower()
            if "service" in lowered or "module" in lowered or "handles" in lowered:
                module_lines.append(f"{document.path}: {line}")
    return module_lines


def _extract_lines(text: str, keywords: tuple[str, ...]) -> list[str]:
    results: list[str] = []
    for line in text.splitlines():
        stripped = line.strip("- ").strip()
        lowered = stripped.lower()
        if stripped and any(keyword in lowered for keyword in keywords):
            if stripped not in results:
                results.append(stripped)
    return results


def _extract_risk_domains(text: str) -> list[str]:
    lowered = text.lower()
    return [keyword for keyword in RISK_KEYWORDS if keyword in lowered]


def _render_project_summary(pack: ProjectContextPack) -> str:
    docs = "\n".join(f"- {document.path}: {document.title}" for document in pack.important_docs)
    return (
        f"# Project Summary\n\n"
        f"Project: {pack.project_name}\n\n"
        f"## Architecture\n{pack.architecture_summary}\n\n"
        f"## Important Docs\n{docs}\n"
    )


def _render_list(title: str, items: list[str]) -> str:
    body = "\n".join(f"- {item}" for item in items) if items else "- No entries discovered yet."
    return f"# {title}\n\n{body}\n"

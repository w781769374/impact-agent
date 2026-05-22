from __future__ import annotations

import hashlib
from pathlib import Path

from impact_agent.models import ProjectDocument


ROOT_DOC_NAMES = ("AGENTS.md", "AGENT.md", "CLAUDE.md", "README.md")
IGNORED_PARTS = {".git", ".impact-agent", "__pycache__", ".venv", "venv", "node_modules"}


def discover_project_documents(repo_path: str | Path) -> list[ProjectDocument]:
    repo = Path(repo_path)
    paths: list[Path] = []

    for name in ROOT_DOC_NAMES:
        path = repo / name
        if path.is_file():
            paths.append(path)

    docs_dir = repo / "docs"
    if docs_dir.is_dir():
        paths.extend(path for path in docs_dir.rglob("*.md") if _is_allowed(path))

    documents = [_read_document(repo, path) for path in sorted(paths, key=lambda item: item.relative_to(repo).as_posix())]
    return documents


def _read_document(repo: Path, path: Path) -> ProjectDocument:
    content = path.read_text(encoding="utf-8", errors="replace")
    relative = path.relative_to(repo).as_posix()
    title = _extract_title(content, relative)
    return ProjectDocument(
        path=relative,
        title=title,
        sha256=hashlib.sha256(content.encode("utf-8")).hexdigest(),
        summary=_compact_summary(content),
    )


def _extract_title(content: str, fallback: str) -> str:
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or fallback
    return fallback


def _compact_summary(content: str, max_lines: int = 8) -> str:
    selected: list[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        selected.append(stripped)
        if len(selected) >= max_lines:
            break
    return "\n".join(selected)


def _is_allowed(path: Path) -> bool:
    return not any(part in IGNORED_PARTS for part in path.parts)

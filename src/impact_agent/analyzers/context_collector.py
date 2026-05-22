from __future__ import annotations

from pathlib import Path
from typing import Iterator


SOURCE_SUFFIXES = {".go", ".py", ".yaml", ".yml", ".json", ".toml", ".sql"}
TEST_SUFFIXES = {".go", ".py"}


def find_callers(repo_path: str | Path, symbol_name: str, max_matches: int = 20) -> list[str]:
    repo = Path(repo_path)
    matches: list[str] = []
    for path in _iter_files(repo, SOURCE_SUFFIXES):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for line_number, line in enumerate(lines, start=1):
            if symbol_name in line:
                relative = path.relative_to(repo).as_posix()
                matches.append(f"{relative}:{line_number}: {line.strip()}")
                if len(matches) >= max_matches:
                    return matches
    return matches


def find_related_tests(repo_path: str | Path, changed_path: str, max_matches: int = 20) -> list[str]:
    repo = Path(repo_path)
    stem = Path(changed_path).stem.replace("_service", "").replace("_handler", "")
    matches: list[str] = []
    for path in _iter_files(repo, TEST_SUFFIXES):
        relative = path.relative_to(repo).as_posix()
        lower_relative = relative.lower()
        if "/test" in f"/{lower_relative}" and stem.lower() in lower_relative:
            matches.append(relative)
            if len(matches) >= max_matches:
                return matches
    return matches


def _iter_files(repo: Path, suffixes: set[str]) -> Iterator[Path]:
    ignored = {".git", ".venv", "venv", "node_modules", "__pycache__"}
    for path in repo.rglob("*"):
        if not path.is_file():
            continue
        if any(part in ignored for part in path.parts):
            continue
        if path.suffix.lower() in suffixes:
            yield path

from __future__ import annotations

from pathlib import PurePosixPath

from impact_agent.models import FileClassification


CONFIG_EXTENSIONS = {".yaml", ".yml", ".json", ".toml", ".ini", ".env"}
SQL_EXTENSIONS = {".sql"}
SCRIPT_EXTENSIONS = {".sh", ".ps1", ".bat"}


def classify_file(path: str) -> FileClassification:
    normalized = path.replace("\\", "/")
    pure = PurePosixPath(normalized)
    suffix = pure.suffix.lower()
    lowered = normalized.lower()
    name = pure.name.lower()

    is_test = (
        "/tests/" in f"/{lowered}"
        or name.startswith("test_")
        or name.endswith("_test.go")
        or name.endswith("_test.py")
        or name.endswith("_spec.py")
    )

    if is_test:
        return FileClassification(path=path, language=_language_from_suffix(suffix), role="test", is_test=True)

    if suffix == ".go":
        return FileClassification(path=path, language="go", role=_role_from_path(lowered), is_test=False)
    if suffix == ".py":
        return FileClassification(path=path, language="python", role=_role_from_path(lowered), is_test=False)
    if suffix in SQL_EXTENSIONS or "migration" in lowered or "migrations/" in lowered:
        return FileClassification(path=path, language="sql", role="db", is_test=False)
    if suffix in CONFIG_EXTENSIONS or "config/" in lowered:
        return FileClassification(path=path, language=_language_from_suffix(suffix), role="config", is_test=False)
    if suffix in SCRIPT_EXTENSIONS:
        return FileClassification(path=path, language="script", role="script", is_test=False)

    return FileClassification(path=path, language=_language_from_suffix(suffix), role="unknown", is_test=False)


def classify_files(paths: list[str]) -> list[FileClassification]:
    return [classify_file(path) for path in paths]


def _language_from_suffix(suffix: str) -> str:
    return {
        ".go": "go",
        ".py": "python",
        ".sql": "sql",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".json": "json",
        ".toml": "toml",
        ".ini": "ini",
        ".env": "env",
    }.get(suffix, "unknown")


def _role_from_path(lowered: str) -> str:
    api_markers = ("handler", "controller", "router", "/api/", "/routes/", "endpoint")
    db_markers = ("repository", "dao", "/db/", "model", "schema", "migration")
    auth_markers = ("auth", "permission", "tenant", "session", "token", "middleware")
    async_markers = ("worker", "consumer", "producer", "queue", "job", "task", "cron", "callback", "webhook")
    shared_markers = ("util", "common", "shared", "sdk", "client", "helper")

    if any(marker in lowered for marker in api_markers):
        return "api"
    if any(marker in lowered for marker in db_markers):
        return "db"
    if any(marker in lowered for marker in auth_markers):
        return "auth"
    if any(marker in lowered for marker in async_markers):
        return "async_job"
    if any(marker in lowered for marker in shared_markers):
        return "shared"
    return "business"

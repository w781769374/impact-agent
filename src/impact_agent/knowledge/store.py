from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from impact_agent.models import CodeSymbol, FileClassification, ProjectContextPack


class KnowledgeStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS project_documents (
                    path TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    summary TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS files (
                    path TEXT PRIMARY KEY,
                    language TEXT NOT NULL,
                    role TEXT NOT NULL,
                    is_test INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS symbols (
                    path TEXT NOT NULL,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    line INTEGER NOT NULL,
                    metadata_json TEXT NOT NULL,
                    PRIMARY KEY (path, name, kind, line)
                );
                """
            )

    def upsert_project_context(self, pack: ProjectContextPack) -> None:
        with self._connect() as conn:
            for document in pack.important_docs:
                conn.execute(
                    """
                    INSERT INTO project_documents(path, title, sha256, summary)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(path) DO UPDATE SET
                        title = excluded.title,
                        sha256 = excluded.sha256,
                        summary = excluded.summary
                    """,
                    (document.path, document.title, document.sha256, document.summary),
                )

    def upsert_file_facts(self, classifications: list[FileClassification], symbols: list[CodeSymbol]) -> None:
        with self._connect() as conn:
            for classification in classifications:
                conn.execute(
                    """
                    INSERT INTO files(path, language, role, is_test)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(path) DO UPDATE SET
                        language = excluded.language,
                        role = excluded.role,
                        is_test = excluded.is_test
                    """,
                    (classification.path, classification.language, classification.role, int(classification.is_test)),
                )
            for symbol in symbols:
                conn.execute(
                    """
                    INSERT INTO symbols(path, name, kind, line, metadata_json)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(path, name, kind, line) DO UPDATE SET
                        metadata_json = excluded.metadata_json
                    """,
                    (symbol.path, symbol.name, symbol.kind, symbol.line, json.dumps(symbol.metadata, ensure_ascii=False)),
                )

    def list_project_documents(self) -> list[tuple[str, str]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT path, title FROM project_documents ORDER BY path").fetchall()
        return [(row[0], row[1]) for row in rows]

    def list_files(self) -> list[tuple[str, str, str, int]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT path, language, role, is_test FROM files ORDER BY path").fetchall()
        return [(row[0], row[1], row[2], row[3]) for row in rows]

    def list_symbols(self) -> list[tuple[str, str, str, int]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT path, name, kind, line FROM symbols ORDER BY path, line, name").fetchall()
        return [(row[0], row[1], row[2], row[3]) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

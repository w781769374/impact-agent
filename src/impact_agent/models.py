from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SignalCategory(str, Enum):
    API = "api"
    BUSINESS = "business"
    DB = "db"
    CONFIG = "config"
    AUTH = "auth"
    ASYNC_JOB = "async_job"
    SHARED = "shared"
    COMPATIBILITY = "compatibility"
    TEST = "test"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ChangedFile:
    path: str
    status: str
    additions: int = 0
    deletions: int = 0


@dataclass(frozen=True)
class FileDiff:
    path: str
    diff: str


@dataclass(frozen=True)
class ChangeSet:
    repo_path: str
    base_ref: str
    target_ref: str
    commits: list[str]
    changed_files: list[ChangedFile]
    file_diffs: list[FileDiff]
    manual_context: str = ""


@dataclass(frozen=True)
class FileClassification:
    path: str
    language: str
    role: str
    is_test: bool


@dataclass(frozen=True)
class CodeSymbol:
    path: str
    name: str
    kind: str
    line: int
    metadata: dict[str, str]


@dataclass(frozen=True)
class ImpactSignal:
    category: SignalCategory
    title: str
    evidence: list[str]
    affected_files: list[str]
    score: int
    confidence: str = "medium"


@dataclass(frozen=True)
class ImpactFinding:
    category: SignalCategory
    title: str
    evidence: list[str]
    confidence: str
    affected_targets: list[str]
    risk_level: RiskLevel
    risk_reasons: list[str]
    test_scope: list[str]
    test_points: list[str]
    questions: list[str]


@dataclass(frozen=True)
class RiskAssessment:
    level: RiskLevel
    score: int
    reasons: list[str]


@dataclass(frozen=True)
class AnalysisResult:
    changeset: ChangeSet
    classifications: list[FileClassification]
    symbols: list[CodeSymbol]
    signals: list[ImpactSignal]
    risk: RiskAssessment
    findings: list[ImpactFinding]
    project_context: ProjectContextPack | None = None


@dataclass(frozen=True)
class ProjectDocument:
    path: str
    title: str
    sha256: str
    summary: str


@dataclass(frozen=True)
class ProjectContextPack:
    project_name: str
    architecture_summary: str
    domain_terms: list[str]
    module_map: list[str]
    testing_rules: list[str]
    release_rules: list[str]
    risk_domains: list[str]
    important_docs: list[ProjectDocument]
    doc_source_hashes: dict[str, str]
    generated_at: str


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return {key: to_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, list):
        return [to_jsonable(item) for item in value]
    if isinstance(value, tuple):
        return [to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    return value

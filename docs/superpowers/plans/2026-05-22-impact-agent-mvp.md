# Test Impact Agent MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first local Claude Code compatible test impact analysis CLI for Go and Python backend repositories.

**Architecture:** The CLI collects deterministic evidence from local Git, classifies changed files, extracts lightweight code signals, scores impact risk, and emits JSON plus Markdown. Claude Code can then use the JSON and selected source context to produce the final human-facing report.

**Tech Stack:** Python 3.11+, standard library, Git CLI, pytest for tests.

---

## File Structure

Create these files:

- `pyproject.toml`: package metadata, pytest config, console script.
- `README.md`: MVP usage and limitations.
- `src/impact_agent/__init__.py`: package marker and version.
- `src/impact_agent/models.py`: dataclasses and enums shared across modules.
- `src/impact_agent/cli.py`: command-line entry point and orchestration.
- `src/impact_agent/inputs/__init__.py`: input package marker.
- `src/impact_agent/inputs/local_git.py`: local Git diff and changed file collection.
- `src/impact_agent/classifiers/__init__.py`: classifier package marker.
- `src/impact_agent/classifiers/file_classifier.py`: file type and role classification.
- `src/impact_agent/analyzers/__init__.py`: analyzer package marker.
- `src/impact_agent/analyzers/python_analyzer.py`: Python AST based symbol and route extraction.
- `src/impact_agent/analyzers/go_analyzer.py`: lightweight Go package, symbol, struct, interface, and route extraction.
- `src/impact_agent/analyzers/context_collector.py`: caller and related test search with caps.
- `src/impact_agent/rules/__init__.py`: rule package marker.
- `src/impact_agent/rules/signals.py`: deterministic impact signal generation.
- `src/impact_agent/scoring/__init__.py`: scoring package marker.
- `src/impact_agent/scoring/risk_scorer.py`: explainable risk score.
- `src/impact_agent/reporters/__init__.py`: reporter package marker.
- `src/impact_agent/reporters/json_reporter.py`: JSON serialization.
- `src/impact_agent/reporters/markdown.py`: standalone Markdown draft.
- `src/impact_agent/prompts/report_prompt.md`: Claude Code report refinement instructions.
- `tests/test_models.py`: model serialization and defaults.
- `tests/test_file_classifier.py`: classification coverage.
- `tests/test_local_git.py`: Git input tests.
- `tests/test_python_analyzer.py`: Python extraction tests.
- `tests/test_go_analyzer.py`: Go extraction tests.
- `tests/test_context_collector.py`: context search tests.
- `tests/test_signals_and_scoring.py`: impact signals and risk tests.
- `tests/test_reporters.py`: JSON and Markdown reporter tests.
- `tests/test_cli.py`: CLI integration tests.
- `tests/fixtures/go_service/`: small Go fixture.
- `tests/fixtures/python_service/`: small Python fixture.

Do not create a Web app, GitLab integration, CI gate, or complete test-case generator in this MVP.

---

### Task 1: Project Skeleton And Model Contracts

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/impact_agent/__init__.py`
- Create: `src/impact_agent/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write the failing model tests**

Create `tests/test_models.py`:

```python
from impact_agent.models import (
    ChangeSet,
    ChangedFile,
    FileDiff,
    ImpactFinding,
    ImpactSignal,
    RiskLevel,
    SignalCategory,
    to_jsonable,
)


def test_changeset_defaults_manual_context_to_empty_string():
    changeset = ChangeSet(
        repo_path="/repo",
        base_ref="master",
        target_ref="HEAD",
        commits=[],
        changed_files=[],
        file_diffs=[],
    )

    assert changeset.manual_context == ""


def test_impact_finding_keeps_evidence_and_confidence():
    finding = ImpactFinding(
        category=SignalCategory.API,
        title="Order create route changed",
        evidence=["internal/order/handler.go: CreateOrder"],
        confidence="high",
        affected_targets=["POST /orders"],
        risk_level=RiskLevel.HIGH,
        risk_reasons=["handler logic changed"],
        test_scope=["order creation"],
        test_points=["old clients can submit without coupon_id"],
        questions=["Should old users be blocked server-side?"],
    )

    assert finding.confidence == "high"
    assert finding.evidence == ["internal/order/handler.go: CreateOrder"]


def test_to_jsonable_serializes_nested_dataclasses_and_enums():
    signal = ImpactSignal(
        category=SignalCategory.CONFIG,
        title="Feature flag changed",
        evidence=["config/app.yaml: coupon_enabled"],
        affected_files=["config/app.yaml"],
        score=2,
        confidence="medium",
    )

    data = to_jsonable(signal)

    assert data["category"] == "config"
    assert data["score"] == 2
    assert data["confidence"] == "medium"
```

- [ ] **Step 2: Run tests and verify they fail because the package does not exist**

Run:

```bash
pytest tests/test_models.py -q
```

Expected: FAIL with `ModuleNotFoundError: No module named 'impact_agent'`.

- [ ] **Step 3: Add package metadata**

Create `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "impact-agent"
version = "0.1.0"
description = "Local test impact analysis agent for Go and Python backend repositories"
requires-python = ">=3.11"
dependencies = []

[project.optional-dependencies]
dev = ["pytest>=8"]

[project.scripts]
impact-agent = "impact_agent.cli:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
```

- [ ] **Step 4: Add package marker**

Create `src/impact_agent/__init__.py`:

```python
__version__ = "0.1.0"
```

- [ ] **Step 5: Add shared models**

Create `src/impact_agent/models.py`:

```python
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
```

- [ ] **Step 6: Add README**

Create `README.md`:

```markdown
# Impact Agent

Impact Agent is a local test impact analysis CLI designed for Claude Code workflows.

The MVP analyzes local Git changes in Go and Python backend repositories, extracts deterministic impact signals, scores risk, and emits JSON plus a Markdown draft.

## MVP Usage

```bash
impact-agent analyze --base master --target HEAD --context "orders support coupon deduction" --output impact-report.md --json-output impact-report.json
```

## MVP Boundary

- Local Git only.
- Go and Python backend code first.
- Evidence-first findings.
- No GitLab dependency in the first version.
- No complete executable test-case generation.
```

- [ ] **Step 7: Run model tests and verify they pass**

Run:

```bash
pytest tests/test_models.py -q
```

Expected: PASS with `3 passed`.

- [ ] **Step 8: Commit**

Run:

```bash
git add pyproject.toml README.md src/impact_agent/__init__.py src/impact_agent/models.py tests/test_models.py
git commit -m "feat: add impact agent model contracts"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 2: File Classifier

**Files:**
- Create: `src/impact_agent/classifiers/__init__.py`
- Create: `src/impact_agent/classifiers/file_classifier.py`
- Create: `tests/test_file_classifier.py`

- [ ] **Step 1: Write failing classifier tests**

Create `tests/test_file_classifier.py`:

```python
from impact_agent.classifiers.file_classifier import classify_file, classify_files


def test_classifies_go_handler_as_go_api():
    result = classify_file("internal/order/handler.go")

    assert result.language == "go"
    assert result.role == "api"
    assert result.is_test is False


def test_classifies_python_fastapi_router_as_python_api():
    result = classify_file("app/api/orders.py")

    assert result.language == "python"
    assert result.role == "api"
    assert result.is_test is False


def test_classifies_sql_migration_as_db():
    result = classify_file("migrations/20260522_add_coupon.sql")

    assert result.language == "sql"
    assert result.role == "db"


def test_classifies_yaml_config_as_config():
    result = classify_file("config/app.yaml")

    assert result.language == "yaml"
    assert result.role == "config"


def test_classifies_tests_by_name_and_path():
    go_test = classify_file("internal/order/service_test.go")
    py_test = classify_file("tests/test_order_service.py")

    assert go_test.is_test is True
    assert go_test.role == "test"
    assert py_test.is_test is True
    assert py_test.role == "test"


def test_classify_files_preserves_order():
    results = classify_files(["a.go", "b.py", "config.yaml"])

    assert [item.path for item in results] == ["a.go", "b.py", "config.yaml"]
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_file_classifier.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `impact_agent.classifiers`.

- [ ] **Step 3: Add classifier package marker**

Create `src/impact_agent/classifiers/__init__.py`:

```python
"""File classification helpers."""
```

- [ ] **Step 4: Implement classifier**

Create `src/impact_agent/classifiers/file_classifier.py`:

```python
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
```

- [ ] **Step 5: Run classifier tests**

Run:

```bash
pytest tests/test_file_classifier.py -q
```

Expected: PASS with `6 passed`.

- [ ] **Step 6: Run model and classifier tests together**

Run:

```bash
pytest tests/test_models.py tests/test_file_classifier.py -q
```

Expected: PASS with `9 passed`.

- [ ] **Step 7: Commit**

Run:

```bash
git add src/impact_agent/classifiers tests/test_file_classifier.py
git commit -m "feat: classify changed files"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 3: Local Git Input

**Files:**
- Create: `src/impact_agent/inputs/__init__.py`
- Create: `src/impact_agent/inputs/local_git.py`
- Create: `tests/test_local_git.py`

- [ ] **Step 1: Write failing local Git tests**

Create `tests/test_local_git.py`:

```python
import subprocess
from pathlib import Path

from impact_agent.inputs.local_git import collect_changeset


def run_git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, text=True, capture_output=True)


def test_collect_changeset_reads_changed_files_and_diffs(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init")
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")

    service = repo / "service.py"
    service.write_text("def total(price):\n    return price\n", encoding="utf-8")
    run_git(repo, "add", "service.py")
    run_git(repo, "commit", "-m", "initial")
    run_git(repo, "branch", "base")

    service.write_text("def total(price, discount):\n    return price - discount\n", encoding="utf-8")

    changeset = collect_changeset(repo_path=repo, base_ref="base", target_ref="HEAD", manual_context="coupon")

    assert changeset.repo_path == str(repo)
    assert changeset.base_ref == "base"
    assert changeset.target_ref == "HEAD"
    assert changeset.manual_context == "coupon"
    assert [item.path for item in changeset.changed_files] == ["service.py"]
    assert "discount" in changeset.file_diffs[0].diff


def test_collect_changeset_includes_uncommitted_changes_against_base(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init")
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")

    config = repo / "config.yaml"
    config.write_text("coupon_enabled: false\n", encoding="utf-8")
    run_git(repo, "add", "config.yaml")
    run_git(repo, "commit", "-m", "initial")
    run_git(repo, "branch", "base")

    config.write_text("coupon_enabled: true\n", encoding="utf-8")

    changeset = collect_changeset(repo_path=repo, base_ref="base", target_ref="HEAD")

    assert changeset.changed_files[0].path == "config.yaml"
    assert "+coupon_enabled: true" in changeset.file_diffs[0].diff
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_local_git.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `impact_agent.inputs`.

- [ ] **Step 3: Add input package marker**

Create `src/impact_agent/inputs/__init__.py`:

```python
"""Input adapters."""
```

- [ ] **Step 4: Implement local Git collection**

Create `src/impact_agent/inputs/local_git.py`:

```python
from __future__ import annotations

import subprocess
from pathlib import Path

from impact_agent.models import ChangedFile, ChangeSet, FileDiff


def collect_changeset(
    repo_path: str | Path,
    base_ref: str,
    target_ref: str = "HEAD",
    manual_context: str = "",
) -> ChangeSet:
    repo = Path(repo_path)
    _run_git(repo, "rev-parse", "--show-toplevel")

    changed_files = _changed_files(repo, base_ref, target_ref)
    file_diffs = [_file_diff(repo, base_ref, target_ref, item.path) for item in changed_files]
    commits = _commits(repo, base_ref, target_ref)

    return ChangeSet(
        repo_path=str(repo),
        base_ref=base_ref,
        target_ref=target_ref,
        commits=commits,
        changed_files=changed_files,
        file_diffs=file_diffs,
        manual_context=manual_context,
    )


def _changed_files(repo: Path, base_ref: str, target_ref: str) -> list[ChangedFile]:
    output = _run_git(repo, "diff", "--numstat", "--name-status", f"{base_ref}...{target_ref}")
    if not output.strip():
        output = _run_git(repo, "diff", "--numstat", "--name-status", base_ref)

    results: list[ChangedFile] = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) == 2:
            status, path = parts
            additions = 0
            deletions = 0
        elif len(parts) >= 3:
            additions_text, deletions_text, path = parts[:3]
            status = "M"
            additions = _to_int(additions_text)
            deletions = _to_int(deletions_text)
        else:
            continue
        results.append(ChangedFile(path=path, status=status, additions=additions, deletions=deletions))
    return results


def _file_diff(repo: Path, base_ref: str, target_ref: str, path: str) -> FileDiff:
    diff = _run_git(repo, "diff", f"{base_ref}...{target_ref}", "--", path)
    if not diff.strip():
        diff = _run_git(repo, "diff", base_ref, "--", path)
    return FileDiff(path=path, diff=diff)


def _commits(repo: Path, base_ref: str, target_ref: str) -> list[str]:
    output = _run_git(repo, "log", "--oneline", f"{base_ref}..{target_ref}")
    return [line for line in output.splitlines() if line.strip()]


def _run_git(repo: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        text=True,
        capture_output=True,
    )
    return completed.stdout


def _to_int(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        return 0
```

- [ ] **Step 5: Run local Git tests**

Run:

```bash
pytest tests/test_local_git.py -q
```

Expected: PASS with `2 passed`.

- [ ] **Step 6: Commit**

Run:

```bash
git add src/impact_agent/inputs tests/test_local_git.py
git commit -m "feat: collect local git changesets"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 4: Python Analyzer

**Files:**
- Create: `src/impact_agent/analyzers/__init__.py`
- Create: `src/impact_agent/analyzers/python_analyzer.py`
- Create: `tests/test_python_analyzer.py`

- [ ] **Step 1: Write failing Python analyzer tests**

Create `tests/test_python_analyzer.py`:

```python
from pathlib import Path

from impact_agent.analyzers.python_analyzer import analyze_python_file


def test_extracts_functions_classes_and_fastapi_routes(tmp_path):
    source = tmp_path / "orders.py"
    source.write_text(
        "\n".join(
            [
                "from fastapi import APIRouter",
                "router = APIRouter()",
                "",
                "class OrderService:",
                "    def total(self, price, discount):",
                "        return price - discount",
                "",
                "@router.post('/orders')",
                "def create_order(payload):",
                "    return payload",
            ]
        ),
        encoding="utf-8",
    )

    symbols = analyze_python_file(source, "app/api/orders.py")

    names = {(symbol.kind, symbol.name) for symbol in symbols}
    assert ("class", "OrderService") in names
    assert ("function", "create_order") in names
    assert ("route", "POST /orders") in names
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_python_analyzer.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `impact_agent.analyzers`.

- [ ] **Step 3: Add analyzer package marker**

Create `src/impact_agent/analyzers/__init__.py`:

```python
"""Code analyzers."""
```

- [ ] **Step 4: Implement Python analyzer**

Create `src/impact_agent/analyzers/python_analyzer.py`:

```python
from __future__ import annotations

import ast
from pathlib import Path

from impact_agent.models import CodeSymbol


HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def analyze_python_file(file_path: str | Path, repo_relative_path: str) -> list[CodeSymbol]:
    path = Path(file_path)
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    symbols: list[CodeSymbol] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            symbols.append(
                CodeSymbol(
                    path=repo_relative_path,
                    name=node.name,
                    kind="class",
                    line=node.lineno,
                    metadata={},
                )
            )
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(
                CodeSymbol(
                    path=repo_relative_path,
                    name=node.name,
                    kind="function",
                    line=node.lineno,
                    metadata={},
                )
            )
            symbols.extend(_routes_for_function(node, repo_relative_path))

    return symbols


def _routes_for_function(node: ast.FunctionDef | ast.AsyncFunctionDef, repo_relative_path: str) -> list[CodeSymbol]:
    routes: list[CodeSymbol] = []
    for decorator in node.decorator_list:
        route = _route_from_decorator(decorator)
        if route:
            routes.append(
                CodeSymbol(
                    path=repo_relative_path,
                    name=route,
                    kind="route",
                    line=node.lineno,
                    metadata={"handler": node.name},
                )
            )
    return routes


def _route_from_decorator(decorator: ast.AST) -> str | None:
    if not isinstance(decorator, ast.Call):
        return None
    if not isinstance(decorator.func, ast.Attribute):
        return None
    method = decorator.func.attr.lower()
    if method not in HTTP_METHODS:
        return None
    if not decorator.args:
        return None
    first = decorator.args[0]
    if not isinstance(first, ast.Constant) or not isinstance(first.value, str):
        return None
    return f"{method.upper()} {first.value}"
```

- [ ] **Step 5: Run Python analyzer tests**

Run:

```bash
pytest tests/test_python_analyzer.py -q
```

Expected: PASS with `1 passed`.

- [ ] **Step 6: Commit**

Run:

```bash
git add src/impact_agent/analyzers tests/test_python_analyzer.py
git commit -m "feat: analyze python backend symbols"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 5: Go Analyzer

**Files:**
- Create: `src/impact_agent/analyzers/go_analyzer.py`
- Create: `tests/test_go_analyzer.py`

- [ ] **Step 1: Write failing Go analyzer tests**

Create `tests/test_go_analyzer.py`:

```python
from pathlib import Path

from impact_agent.analyzers.go_analyzer import analyze_go_file


def test_extracts_go_package_functions_methods_structs_interfaces_and_routes(tmp_path):
    source = tmp_path / "handler.go"
    source.write_text(
        "\n".join(
            [
                "package order",
                "",
                "type CreateOrderRequest struct {",
                "    CouponID string",
                "}",
                "",
                "type OrderRepository interface {",
                "    Save() error",
                "}",
                "",
                "func (h *Handler) CreateOrder() {",
                "}",
                "",
                "func RegisterRoutes(r *gin.Engine) {",
                "    r.POST(\"/orders\", handler.CreateOrder)",
                "}",
            ]
        ),
        encoding="utf-8",
    )

    symbols = analyze_go_file(source, "internal/order/handler.go")

    names = {(symbol.kind, symbol.name) for symbol in symbols}
    assert ("package", "order") in names
    assert ("struct", "CreateOrderRequest") in names
    assert ("interface", "OrderRepository") in names
    assert ("method", "Handler.CreateOrder") in names
    assert ("function", "RegisterRoutes") in names
    assert ("route", "POST /orders") in names
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_go_analyzer.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `impact_agent.analyzers.go_analyzer`.

- [ ] **Step 3: Implement Go analyzer**

Create `src/impact_agent/analyzers/go_analyzer.py`:

```python
from __future__ import annotations

import re
from pathlib import Path

from impact_agent.models import CodeSymbol


PACKAGE_RE = re.compile(r"^\s*package\s+(\w+)")
STRUCT_RE = re.compile(r"^\s*type\s+(\w+)\s+struct\s*\{")
INTERFACE_RE = re.compile(r"^\s*type\s+(\w+)\s+interface\s*\{")
FUNC_RE = re.compile(r"^\s*func\s+(\w+)\s*\(")
METHOD_RE = re.compile(r"^\s*func\s+\(\s*\w+\s+\*?(\w+)\s*\)\s+(\w+)\s*\(")
ROUTE_RE = re.compile(r"\.(GET|POST|PUT|PATCH|DELETE)\s*\(\s*\"([^\"]+)\"")


def analyze_go_file(file_path: str | Path, repo_relative_path: str) -> list[CodeSymbol]:
    path = Path(file_path)
    symbols: list[CodeSymbol] = []

    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        package_match = PACKAGE_RE.match(line)
        if package_match:
            symbols.append(_symbol(repo_relative_path, package_match.group(1), "package", line_number))

        struct_match = STRUCT_RE.match(line)
        if struct_match:
            symbols.append(_symbol(repo_relative_path, struct_match.group(1), "struct", line_number))

        interface_match = INTERFACE_RE.match(line)
        if interface_match:
            symbols.append(_symbol(repo_relative_path, interface_match.group(1), "interface", line_number))

        method_match = METHOD_RE.match(line)
        if method_match:
            receiver, name = method_match.groups()
            symbols.append(_symbol(repo_relative_path, f"{receiver}.{name}", "method", line_number))
            continue

        function_match = FUNC_RE.match(line)
        if function_match:
            symbols.append(_symbol(repo_relative_path, function_match.group(1), "function", line_number))

        route_match = ROUTE_RE.search(line)
        if route_match:
            method, route = route_match.groups()
            symbols.append(_symbol(repo_relative_path, f"{method} {route}", "route", line_number))

    return symbols


def _symbol(path: str, name: str, kind: str, line: int) -> CodeSymbol:
    return CodeSymbol(path=path, name=name, kind=kind, line=line, metadata={})
```

- [ ] **Step 4: Run Go analyzer tests**

Run:

```bash
pytest tests/test_go_analyzer.py -q
```

Expected: PASS with `1 passed`.

- [ ] **Step 5: Commit**

Run:

```bash
git add src/impact_agent/analyzers/go_analyzer.py tests/test_go_analyzer.py
git commit -m "feat: analyze go backend symbols"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 6: Context Collector

**Files:**
- Create: `src/impact_agent/analyzers/context_collector.py`
- Create: `tests/test_context_collector.py`

- [ ] **Step 1: Write failing context collector tests**

Create `tests/test_context_collector.py`:

```python
from pathlib import Path

from impact_agent.analyzers.context_collector import find_callers, find_related_tests


def test_find_callers_returns_capped_matches(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "a.py").write_text("from svc import calculate_total\ncalculate_total(1)\n", encoding="utf-8")
    (repo / "b.py").write_text("calculate_total(2)\n", encoding="utf-8")
    (repo / "c.py").write_text("calculate_total(3)\n", encoding="utf-8")

    matches = find_callers(repo, symbol_name="calculate_total", max_matches=2)

    assert len(matches) == 2
    assert all("calculate_total" in match for match in matches)


def test_find_related_tests_matches_module_name(tmp_path):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "tests" / "test_order_service.py").write_text("def test_order():\n    assert True\n", encoding="utf-8")

    tests = find_related_tests(repo, changed_path="app/order_service.py")

    assert tests == ["tests/test_order_service.py"]
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_context_collector.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `impact_agent.analyzers.context_collector`.

- [ ] **Step 3: Implement context collector**

Create `src/impact_agent/analyzers/context_collector.py`:

```python
from __future__ import annotations

from pathlib import Path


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


def _iter_files(repo: Path, suffixes: set[str]):
    ignored = {".git", ".venv", "venv", "node_modules", "__pycache__"}
    for path in repo.rglob("*"):
        if not path.is_file():
            continue
        if any(part in ignored for part in path.parts):
            continue
        if path.suffix.lower() in suffixes:
            yield path
```

- [ ] **Step 4: Run context collector tests**

Run:

```bash
pytest tests/test_context_collector.py -q
```

Expected: PASS with `2 passed`.

- [ ] **Step 5: Commit**

Run:

```bash
git add src/impact_agent/analyzers/context_collector.py tests/test_context_collector.py
git commit -m "feat: collect bounded code context"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 7: Impact Signals And Risk Scoring

**Files:**
- Create: `src/impact_agent/rules/__init__.py`
- Create: `src/impact_agent/rules/signals.py`
- Create: `src/impact_agent/scoring/__init__.py`
- Create: `src/impact_agent/scoring/risk_scorer.py`
- Create: `tests/test_signals_and_scoring.py`

- [ ] **Step 1: Write failing signal and scoring tests**

Create `tests/test_signals_and_scoring.py`:

```python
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
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_signals_and_scoring.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `impact_agent.rules`.

- [ ] **Step 3: Add package markers**

Create `src/impact_agent/rules/__init__.py`:

```python
"""Impact signal rules."""
```

Create `src/impact_agent/scoring/__init__.py`:

```python
"""Risk scoring."""
```

- [ ] **Step 4: Implement impact signal generation**

Create `src/impact_agent/rules/signals.py`:

```python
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
```

- [ ] **Step 5: Implement risk scorer**

Create `src/impact_agent/scoring/risk_scorer.py`:

```python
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
```

- [ ] **Step 6: Run signal and scoring tests**

Run:

```bash
pytest tests/test_signals_and_scoring.py -q
```

Expected: PASS with `2 passed`.

- [ ] **Step 7: Commit**

Run:

```bash
git add src/impact_agent/rules src/impact_agent/scoring tests/test_signals_and_scoring.py
git commit -m "feat: generate impact signals and risk scores"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 8: JSON And Markdown Reporters

**Files:**
- Create: `src/impact_agent/reporters/__init__.py`
- Create: `src/impact_agent/reporters/json_reporter.py`
- Create: `src/impact_agent/reporters/markdown.py`
- Create: `tests/test_reporters.py`

- [ ] **Step 1: Write failing reporter tests**

Create `tests/test_reporters.py`:

```python
import json

from impact_agent.models import (
    AnalysisResult,
    ChangeSet,
    ImpactSignal,
    RiskAssessment,
    RiskLevel,
    SignalCategory,
)
from impact_agent.reporters.json_reporter import render_json
from impact_agent.reporters.markdown import render_markdown


def sample_result():
    changeset = ChangeSet(
        repo_path="/repo",
        base_ref="master",
        target_ref="HEAD",
        commits=[],
        changed_files=[],
        file_diffs=[],
        manual_context="coupon",
    )
    signal = ImpactSignal(
        category=SignalCategory.API,
        title="API or route code changed: internal/order/handler.go",
        evidence=["internal/order/handler.go:10: POST /orders"],
        affected_files=["internal/order/handler.go"],
        score=2,
        confidence="high",
    )
    risk = RiskAssessment(level=RiskLevel.MEDIUM, score=4, reasons=["api or route related change detected"])
    return AnalysisResult(
        changeset=changeset,
        classifications=[],
        symbols=[],
        signals=[signal],
        risk=risk,
        findings=[],
    )


def test_render_json_contains_risk_and_signals():
    rendered = render_json(sample_result())
    data = json.loads(rendered)

    assert data["risk"]["level"] == "medium"
    assert data["signals"][0]["category"] == "api"


def test_render_markdown_contains_required_sections():
    rendered = render_markdown(sample_result())

    assert "# Test Impact Assessment Report" in rendered
    assert "## 1. Summary" in rendered
    assert "## 5. Suggested Test Scope" in rendered
    assert "internal/order/handler.go:10: POST /orders" in rendered
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_reporters.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `impact_agent.reporters`.

- [ ] **Step 3: Add reporter package marker**

Create `src/impact_agent/reporters/__init__.py`:

```python
"""Report renderers."""
```

- [ ] **Step 4: Implement JSON reporter**

Create `src/impact_agent/reporters/json_reporter.py`:

```python
from __future__ import annotations

import json

from impact_agent.models import AnalysisResult, to_jsonable


def render_json(result: AnalysisResult) -> str:
    return json.dumps(to_jsonable(result), ensure_ascii=False, indent=2)
```

- [ ] **Step 5: Implement Markdown reporter**

Create `src/impact_agent/reporters/markdown.py`:

```python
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
```

- [ ] **Step 6: Run reporter tests**

Run:

```bash
pytest tests/test_reporters.py -q
```

Expected: PASS with `2 passed`.

- [ ] **Step 7: Commit**

Run:

```bash
git add src/impact_agent/reporters tests/test_reporters.py
git commit -m "feat: render impact reports"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 9: CLI Orchestration

**Files:**
- Create: `src/impact_agent/cli.py`
- Create: `src/impact_agent/prompts/report_prompt.md`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing CLI integration test**

Create `tests/test_cli.py`:

```python
import subprocess
from pathlib import Path

from impact_agent.cli import main


def run_git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, text=True, capture_output=True)


def test_cli_analyze_writes_markdown_and_json(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init")
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")

    source = repo / "handler.py"
    source.write_text("def create_order():\n    return {'ok': True}\n", encoding="utf-8")
    run_git(repo, "add", "handler.py")
    run_git(repo, "commit", "-m", "initial")
    run_git(repo, "branch", "base")

    source.write_text("def create_order(coupon_id=None):\n    return {'ok': True, 'coupon_id': coupon_id}\n", encoding="utf-8")
    markdown = tmp_path / "impact.md"
    json_file = tmp_path / "impact.json"

    exit_code = main(
        [
            "analyze",
            "--repo",
            str(repo),
            "--base",
            "base",
            "--target",
            "HEAD",
            "--context",
            "coupon order",
            "--output",
            str(markdown),
            "--json-output",
            str(json_file),
        ]
    )

    assert exit_code == 0
    assert "# Test Impact Assessment Report" in markdown.read_text(encoding="utf-8")
    assert '"manual_context": "coupon order"' in json_file.read_text(encoding="utf-8")
```

- [ ] **Step 2: Run tests and verify import failure**

Run:

```bash
pytest tests/test_cli.py -q
```

Expected: FAIL with `ModuleNotFoundError` or `ImportError` for missing `impact_agent.cli`.

- [ ] **Step 3: Implement CLI orchestration**

Create `src/impact_agent/cli.py`:

```python
from __future__ import annotations

import argparse
from pathlib import Path

from impact_agent.analyzers.go_analyzer import analyze_go_file
from impact_agent.analyzers.python_analyzer import analyze_python_file
from impact_agent.classifiers.file_classifier import classify_files
from impact_agent.inputs.local_git import collect_changeset
from impact_agent.models import AnalysisResult, CodeSymbol
from impact_agent.reporters.json_reporter import render_json
from impact_agent.reporters.markdown import render_markdown
from impact_agent.rules.signals import build_signals
from impact_agent.scoring.risk_scorer import score_risk


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="impact-agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser("analyze")
    analyze.add_argument("--repo", default=".")
    analyze.add_argument("--base", required=True)
    analyze.add_argument("--target", default="HEAD")
    analyze.add_argument("--context", default="")
    analyze.add_argument("--output")
    analyze.add_argument("--json-output")

    args = parser.parse_args(argv)
    if args.command == "analyze":
        return _analyze(args)
    return 2


def _analyze(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    changeset = collect_changeset(repo, args.base, args.target, args.context)
    classifications = classify_files([item.path for item in changeset.changed_files])
    symbols = _collect_symbols(repo, classifications)
    signals = build_signals(changeset.changed_files, classifications, symbols, changeset.manual_context)
    risk = score_risk(signals, changeset.changed_files, classifications)
    result = AnalysisResult(
        changeset=changeset,
        classifications=classifications,
        symbols=symbols,
        signals=signals,
        risk=risk,
        findings=[],
    )

    markdown = render_markdown(result)
    json_text = render_json(result)

    if args.output:
        Path(args.output).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_output:
        Path(args.json_output).write_text(json_text, encoding="utf-8")
    return 0


def _collect_symbols(repo: Path, classifications) -> list[CodeSymbol]:
    symbols: list[CodeSymbol] = []
    for classification in classifications:
        path = repo / classification.path
        if not path.exists() or classification.is_test:
            continue
        if classification.language == "python":
            symbols.extend(analyze_python_file(path, classification.path))
        elif classification.language == "go":
            symbols.extend(analyze_go_file(path, classification.path))
    return symbols


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Add Claude Code prompt**

Create `src/impact_agent/prompts/report_prompt.md`:

```markdown
# Claude Code Report Refinement Prompt

Use the deterministic JSON from `impact-agent analyze` as evidence.

Rules:

- Keep high-risk findings evidence-backed.
- Cite file paths, symbols, routes, config keys, SQL files, or diff evidence.
- Convert low-confidence or unknown signals into confirmation questions.
- Produce test scope and test points, not complete executable test cases.
- Name lower-investment areas when evidence supports them.
- Do not claim full business-chain discovery when the JSON does not support it.
```

- [ ] **Step 5: Run CLI test**

Run:

```bash
pytest tests/test_cli.py -q
```

Expected: PASS with `1 passed`.

- [ ] **Step 6: Run full test suite**

Run:

```bash
pytest -q
```

Expected: PASS with all tests passing.

- [ ] **Step 7: Commit**

Run:

```bash
git add src/impact_agent/cli.py src/impact_agent/prompts/report_prompt.md tests/test_cli.py
git commit -m "feat: add impact analysis cli"
```

Expected: commit succeeds after repository Git identity is configured.

---

### Task 10: Fixture Repositories And End-To-End Acceptance

**Files:**
- Create: `tests/fixtures/go_service/internal/order/handler.go`
- Create: `tests/fixtures/go_service/internal/order/service.go`
- Create: `tests/fixtures/go_service/migrations/001_add_coupon.sql`
- Create: `tests/fixtures/python_service/app/api/orders.py`
- Create: `tests/fixtures/python_service/app/services/order_service.py`
- Create: `tests/fixtures/python_service/config/app.yaml`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Add end-to-end fixture assertions to CLI tests**

Append to `tests/test_cli.py`:

```python
def test_cli_analyze_on_fixture_repo_surfaces_api_db_and_config(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init")
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")

    (repo / "internal" / "order").mkdir(parents=True)
    (repo / "migrations").mkdir()
    (repo / "config").mkdir()
    (repo / "internal" / "order" / "handler.go").write_text(
        "package order\nfunc RegisterRoutes(r *gin.Engine) {\n    r.POST(\"/orders\", handler.CreateOrder)\n}\n",
        encoding="utf-8",
    )
    (repo / "migrations" / "001_add_coupon.sql").write_text("ALTER TABLE orders ADD coupon_id TEXT;\n", encoding="utf-8")
    (repo / "config" / "app.yaml").write_text("coupon_enabled: true\n", encoding="utf-8")
    run_git(repo, "add", ".")
    run_git(repo, "commit", "-m", "initial")
    run_git(repo, "branch", "base")

    (repo / "internal" / "order" / "handler.go").write_text(
        "package order\nfunc RegisterRoutes(r *gin.Engine) {\n    r.POST(\"/orders\", handler.CreateOrder)\n    r.POST(\"/orders/preview\", handler.PreviewOrder)\n}\n",
        encoding="utf-8",
    )
    (repo / "migrations" / "001_add_coupon.sql").write_text(
        "ALTER TABLE orders ADD coupon_id TEXT;\nALTER TABLE orders ADD discount_amount INTEGER;\n",
        encoding="utf-8",
    )

    markdown = tmp_path / "impact.md"
    json_file = tmp_path / "impact.json"
    exit_code = main(
        [
            "analyze",
            "--repo",
            str(repo),
            "--base",
            "base",
            "--output",
            str(markdown),
            "--json-output",
            str(json_file),
        ]
    )

    report = markdown.read_text(encoding="utf-8")
    json_text = json_file.read_text(encoding="utf-8")
    assert exit_code == 0
    assert "POST /orders/preview" in report
    assert '"category": "api"' in json_text
    assert '"category": "db"' in json_text
```

- [ ] **Step 2: Run the new test and verify it fails if fixtures or analysis are incomplete**

Run:

```bash
pytest tests/test_cli.py::test_cli_analyze_on_fixture_repo_surfaces_api_db_and_config -q
```

Expected: FAIL until the CLI and analyzers surface the route and DB signal.

- [ ] **Step 3: Add static fixture files for future manual experiments**

Create `tests/fixtures/go_service/internal/order/handler.go`:

```go
package order

func RegisterRoutes(r *gin.Engine) {
    r.POST("/orders", handler.CreateOrder)
}
```

Create `tests/fixtures/go_service/internal/order/service.go`:

```go
package order

func CalculatePayAmount(price int, discount int) int {
    return price - discount
}
```

Create `tests/fixtures/go_service/migrations/001_add_coupon.sql`:

```sql
ALTER TABLE orders ADD coupon_id TEXT;
```

Create `tests/fixtures/python_service/app/api/orders.py`:

```python
from fastapi import APIRouter

router = APIRouter()


@router.post("/orders")
def create_order(payload: dict):
    return payload
```

Create `tests/fixtures/python_service/app/services/order_service.py`:

```python
def calculate_pay_amount(price: int, discount: int) -> int:
    return price - discount
```

Create `tests/fixtures/python_service/config/app.yaml`:

```yaml
coupon_enabled: true
```

- [ ] **Step 4: Run full test suite**

Run:

```bash
pytest -q
```

Expected: PASS with all tests passing.

- [ ] **Step 5: Run CLI manually on a temporary fixture repo**

Run:

```bash
pytest tests/test_cli.py -q
```

Expected: PASS, proving the CLI can produce Markdown and JSON from local Git changes.

- [ ] **Step 6: Commit**

Run:

```bash
git add tests/fixtures tests/test_cli.py
git commit -m "test: add fixture-based end-to-end coverage"
```

Expected: commit succeeds after repository Git identity is configured.

---

## Self-Review Checklist

- Spec coverage: Tasks cover local Git collection, file classification, Python analysis, Go analysis, context caps, deterministic signals, explainable risk scoring, JSON output, Markdown output, CLI integration, Claude Code prompt, and fixtures.
- MVP boundary: No Web app, no GitLab dependency, no CI gate, no complete test-case generation.
- TDD order: Each task starts with failing tests before production code.
- Evidence-first design: Signals and reports retain file paths, symbols, routes, and reasons.
- Implementation decisions: Python standard library and Git CLI are used first.
- Known repository issue: Commit steps require repository Git identity to be configured.

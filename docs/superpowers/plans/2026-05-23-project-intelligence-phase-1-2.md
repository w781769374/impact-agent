# Project Intelligence Phase 1/2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add urgent Phase 1/2 project intelligence support: discover project guidance files, build a compact ProjectContextPack, persist project knowledge in local SQLite, and include that context in analysis output.

**Architecture:** Add a `project_context` package for document discovery and deterministic context packing, plus a `knowledge` package backed by SQLite. Extend CLI with `impact-agent index` and make `impact-agent analyze` load/update the local context store without requiring GitLab or network access.

**Tech Stack:** Python 3.11+ standard library, SQLite via `sqlite3`, Git CLI, pytest.

---

## File Structure

- Create `src/impact_agent/project_context/__init__.py`
- Create `src/impact_agent/project_context/documents.py`
- Create `src/impact_agent/project_context/context_pack.py`
- Create `src/impact_agent/knowledge/__init__.py`
- Create `src/impact_agent/knowledge/store.py`
- Modify `src/impact_agent/models.py`
- Modify `src/impact_agent/cli.py`
- Modify `src/impact_agent/reporters/markdown.py`
- Modify `src/impact_agent/reporters/json_reporter.py`
- Modify `.gitignore`
- Test `tests/test_project_context.py`
- Test `tests/test_knowledge_store.py`
- Test `tests/test_cli_project_intelligence.py`

## Tasks

### Task 1: Project Context Pack

- [ ] Write failing tests in `tests/test_project_context.py` for discovering `AGENTS.md`, `CLAUDE.md`, `README.md`, and `docs/**/*.md`.
- [ ] Verify tests fail because `impact_agent.project_context` does not exist.
- [ ] Implement `ProjectDocument` and `ProjectContextPack` models in `src/impact_agent/models.py`.
- [ ] Implement document discovery with source hashes in `src/impact_agent/project_context/documents.py`.
- [ ] Implement deterministic context pack generation in `src/impact_agent/project_context/context_pack.py`.
- [ ] Verify `pytest tests/test_project_context.py -q` passes.

### Task 2: SQLite Knowledge Store

- [ ] Write failing tests in `tests/test_knowledge_store.py` for creating `.impact-agent/project.db`, upserting project docs, and storing file/symbol facts.
- [ ] Verify tests fail because `impact_agent.knowledge` does not exist.
- [ ] Implement SQLite schema and upsert/query helpers in `src/impact_agent/knowledge/store.py`.
- [ ] Verify `pytest tests/test_knowledge_store.py -q` passes.

### Task 3: CLI Integration

- [ ] Write failing tests in `tests/test_cli_project_intelligence.py` for `impact-agent index` and for `analyze` including `project_context` in JSON and Markdown.
- [ ] Verify tests fail because CLI does not support `index` or project context output.
- [ ] Extend `impact-agent index --repo <path> --store-dir <path>` to build context pack, write generated summaries, and persist docs.
- [ ] Extend `impact-agent analyze` to load/build project context, persist changed file/symbol facts, and include context in `AnalysisResult`.
- [ ] Update Markdown output with a `Project Context` section.
- [ ] Verify `pytest tests/test_cli_project_intelligence.py -q` passes.

### Task 4: Final Verification

- [ ] Run `pytest -q`.
- [ ] Confirm `.impact-agent/` is ignored by Git.
- [ ] Stage implementation files.

## Acceptance Criteria

- `impact-agent index` creates a local knowledge store and generated project summary files.
- `impact-agent analyze` includes compact project context in JSON and Markdown.
- Project instruction files are hashed so unchanged docs can be reused later.
- The store records project docs, file facts, and symbol facts.
- No model guesses are stored as business facts.
- All tests pass.

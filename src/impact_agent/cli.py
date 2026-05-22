from __future__ import annotations

import argparse
from pathlib import Path

from impact_agent.analyzers.go_analyzer import analyze_go_file
from impact_agent.analyzers.python_analyzer import analyze_python_file
from impact_agent.classifiers.file_classifier import classify_files
from impact_agent.inputs.local_git import collect_changeset
from impact_agent.knowledge.store import KnowledgeStore
from impact_agent.models import AnalysisResult, CodeSymbol, FileClassification
from impact_agent.project_context.context_pack import build_project_context_pack, write_generated_context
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

    index = subparsers.add_parser("index")
    index.add_argument("--repo", default=".")
    index.add_argument("--store-dir")

    args = parser.parse_args(argv)
    if args.command == "analyze":
        return _analyze(args)
    if args.command == "index":
        return _index(args)
    return 2


def _index(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    store_dir = Path(args.store_dir).resolve() if args.store_dir else repo / ".impact-agent"
    pack = build_project_context_pack(repo)
    write_generated_context(repo, pack)
    store = KnowledgeStore(store_dir / "project.db")
    store.initialize()
    store.upsert_project_context(pack)
    return 0


def _analyze(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    project_context = build_project_context_pack(repo)
    write_generated_context(repo, project_context)
    changeset = collect_changeset(repo, args.base, args.target, args.context)
    classifications = classify_files([item.path for item in changeset.changed_files])
    symbols = _collect_symbols(repo, classifications)
    signals = build_signals(changeset.changed_files, classifications, symbols, changeset.manual_context)
    risk = score_risk(signals, changeset.changed_files, classifications)
    store = KnowledgeStore(repo / ".impact-agent" / "project.db")
    store.initialize()
    store.upsert_project_context(project_context)
    store.upsert_file_facts(classifications, symbols)
    result = AnalysisResult(
        changeset=changeset,
        classifications=classifications,
        symbols=symbols,
        signals=signals,
        risk=risk,
        findings=[],
        project_context=project_context,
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


def _collect_symbols(repo: Path, classifications: list[FileClassification]) -> list[CodeSymbol]:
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

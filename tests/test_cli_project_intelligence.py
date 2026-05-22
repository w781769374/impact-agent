import json
import subprocess
from pathlib import Path

from impact_agent.cli import main


def run_git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


def test_cli_index_writes_context_pack_and_knowledge_store(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "AGENTS.md").write_text("# Agents\nPayment changes need regression testing.\n", encoding="utf-8")
    (repo / "README.md").write_text("# Order Service\nHandles orders and coupons.\n", encoding="utf-8")

    exit_code = main(["index", "--repo", str(repo)])

    assert exit_code == 0
    assert (repo / ".impact-agent" / "project.db").exists()
    assert (repo / ".impact-agent" / "generated" / "project-summary.md").exists()
    summary = (repo / ".impact-agent" / "generated" / "project-summary.md").read_text(encoding="utf-8")
    assert "Order Service" in summary


def test_analyze_includes_project_context_in_json_and_markdown(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init")
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")
    (repo / "AGENTS.md").write_text("# Agents\nPayment changes need regression testing.\n", encoding="utf-8")
    source = repo / "handler.py"
    source.write_text("def create_order():\n    return {'ok': True}\n", encoding="utf-8")
    run_git(repo, "add", ".")
    run_git(repo, "commit", "-m", "initial")
    run_git(repo, "branch", "base")

    source.write_text("def create_order(coupon_id=None):\n    return {'coupon_id': coupon_id}\n", encoding="utf-8")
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

    data = json.loads(json_file.read_text(encoding="utf-8"))
    report = markdown.read_text(encoding="utf-8")
    assert exit_code == 0
    assert data["project_context"]["project_name"] == "repo"
    assert "Payment changes need regression testing." in data["project_context"]["testing_rules"]
    assert "## Project Context" in report
    assert (repo / ".impact-agent" / "project.db").exists()

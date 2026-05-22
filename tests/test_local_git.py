import subprocess
from pathlib import Path

from impact_agent.inputs.local_git import collect_changeset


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

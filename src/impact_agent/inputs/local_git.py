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
    top_level = _run_git(repo, "rev-parse", "--show-toplevel").strip()
    repo = Path(top_level) if top_level else repo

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
    output = _diff_numstat(repo, base_ref, target_ref)
    results: list[ChangedFile] = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        additions_text, deletions_text, path = parts[:3]
        results.append(
            ChangedFile(
                path=path,
                status="M",
                additions=_to_int(additions_text),
                deletions=_to_int(deletions_text),
            )
        )
    return results


def _file_diff(repo: Path, base_ref: str, target_ref: str, path: str) -> FileDiff:
    diff = _run_git(repo, "diff", f"{base_ref}...{target_ref}", "--", path)
    if not diff.strip():
        diff = _run_git(repo, "diff", base_ref, "--", path)
    return FileDiff(path=path, diff=diff)


def _commits(repo: Path, base_ref: str, target_ref: str) -> list[str]:
    output = _run_git(repo, "log", "--oneline", f"{base_ref}..{target_ref}")
    return [line for line in output.splitlines() if line.strip()]


def _diff_numstat(repo: Path, base_ref: str, target_ref: str) -> str:
    output = _run_git(repo, "diff", "--numstat", f"{base_ref}...{target_ref}")
    if not output.strip():
        output = _run_git(repo, "diff", "--numstat", base_ref)
    return output


def _run_git(repo: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    return completed.stdout


def _to_int(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        return 0

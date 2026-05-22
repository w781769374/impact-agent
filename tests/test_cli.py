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


def test_static_fixtures_exist_for_manual_experiments():
    fixture_paths = [
        Path("tests/fixtures/go_service/internal/order/handler.go"),
        Path("tests/fixtures/go_service/internal/order/service.go"),
        Path("tests/fixtures/go_service/migrations/001_add_coupon.sql"),
        Path("tests/fixtures/python_service/app/api/orders.py"),
        Path("tests/fixtures/python_service/app/services/order_service.py"),
        Path("tests/fixtures/python_service/config/app.yaml"),
    ]

    assert all(path.exists() for path in fixture_paths)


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

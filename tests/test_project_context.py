from impact_agent.project_context.context_pack import build_project_context_pack, write_generated_context
from impact_agent.project_context.documents import discover_project_documents


def test_discovers_agent_claude_readme_and_docs(tmp_path):
    (tmp_path / "AGENTS.md").write_text("# Agents\nPayment changes need regression.\n", encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("# Claude\nUse compact context.\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Billing Service\nOrder and coupon backend.\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "testing.md").write_text("# Testing\nOld clients require compatibility checks.\n", encoding="utf-8")
    (tmp_path / ".impact-agent").mkdir()
    (tmp_path / ".impact-agent" / "generated.md").write_text("ignore me\n", encoding="utf-8")

    documents = discover_project_documents(tmp_path)

    paths = [document.path for document in documents]
    assert paths == ["AGENTS.md", "CLAUDE.md", "README.md", "docs/testing.md"]
    assert all(document.sha256 for document in documents)


def test_build_project_context_pack_extracts_rules_and_domains(tmp_path):
    (tmp_path / "AGENTS.md").write_text(
        "\n".join(
            [
                "# Agents",
                "Payment and permission changes require focused regression testing.",
                "Tenant isolation is a sensitive risk domain.",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text("# Order Service\nHandles orders, coupons, and refunds.\n", encoding="utf-8")

    pack = build_project_context_pack(tmp_path)

    assert pack.project_name == tmp_path.name
    assert "Order Service" in pack.architecture_summary
    assert "Payment and permission changes require focused regression testing." in pack.testing_rules
    assert "payment" in pack.risk_domains
    assert "permission" in pack.risk_domains
    assert "tenant" in pack.risk_domains
    assert "AGENTS.md" in pack.doc_source_hashes


def test_write_generated_context_outputs_compact_markdown(tmp_path):
    (tmp_path / "README.md").write_text("# Order Service\nHandles orders.\n", encoding="utf-8")
    pack = build_project_context_pack(tmp_path)

    output_dir = write_generated_context(tmp_path, pack)

    assert (output_dir / "project-summary.md").exists()
    assert (output_dir / "module-map.md").exists()
    assert (output_dir / "risk-knowledge.md").exists()
    assert "Order Service" in (output_dir / "project-summary.md").read_text(encoding="utf-8")

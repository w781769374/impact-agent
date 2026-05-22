from impact_agent.knowledge.store import KnowledgeStore
from impact_agent.models import CodeSymbol, FileClassification
from impact_agent.project_context.context_pack import build_project_context_pack


def test_knowledge_store_persists_project_documents(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "AGENTS.md").write_text("# Agents\nPayment changes need regression.\n", encoding="utf-8")
    pack = build_project_context_pack(repo)
    store = KnowledgeStore(repo / ".impact-agent" / "project.db")

    store.initialize()
    store.upsert_project_context(pack)

    documents = store.list_project_documents()
    assert documents == [("AGENTS.md", "Agents")]


def test_knowledge_store_persists_file_and_symbol_facts(tmp_path):
    store = KnowledgeStore(tmp_path / "project.db")
    store.initialize()
    classification = FileClassification(
        path="internal/order/handler.go",
        language="go",
        role="api",
        is_test=False,
    )
    symbol = CodeSymbol(
        path="internal/order/handler.go",
        name="POST /orders",
        kind="route",
        line=12,
        metadata={"handler": "CreateOrder"},
    )

    store.upsert_file_facts([classification], [symbol])

    assert store.list_files() == [("internal/order/handler.go", "go", "api", 0)]
    assert store.list_symbols() == [("internal/order/handler.go", "POST /orders", "route", 12)]

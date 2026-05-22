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

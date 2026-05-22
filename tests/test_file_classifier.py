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

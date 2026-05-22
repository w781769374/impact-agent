from impact_agent.analyzers.python_analyzer import analyze_python_file


def test_extracts_functions_classes_and_fastapi_routes(tmp_path):
    source = tmp_path / "orders.py"
    source.write_text(
        "\n".join(
            [
                "from fastapi import APIRouter",
                "router = APIRouter()",
                "",
                "class OrderService:",
                "    def total(self, price, discount):",
                "        return price - discount",
                "",
                "@router.post('/orders')",
                "def create_order(payload):",
                "    return payload",
            ]
        ),
        encoding="utf-8",
    )

    symbols = analyze_python_file(source, "app/api/orders.py")

    names = {(symbol.kind, symbol.name) for symbol in symbols}
    assert ("class", "OrderService") in names
    assert ("function", "create_order") in names
    assert ("route", "POST /orders") in names

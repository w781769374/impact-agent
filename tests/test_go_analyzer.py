from impact_agent.analyzers.go_analyzer import analyze_go_file


def test_extracts_go_package_functions_methods_structs_interfaces_and_routes(tmp_path):
    source = tmp_path / "handler.go"
    source.write_text(
        "\n".join(
            [
                "package order",
                "",
                "type CreateOrderRequest struct {",
                "    CouponID string",
                "}",
                "",
                "type OrderRepository interface {",
                "    Save() error",
                "}",
                "",
                "func (h *Handler) CreateOrder() {",
                "}",
                "",
                "func RegisterRoutes(r *gin.Engine) {",
                "    r.POST(\"/orders\", handler.CreateOrder)",
                "}",
            ]
        ),
        encoding="utf-8",
    )

    symbols = analyze_go_file(source, "internal/order/handler.go")

    names = {(symbol.kind, symbol.name) for symbol in symbols}
    assert ("package", "order") in names
    assert ("struct", "CreateOrderRequest") in names
    assert ("interface", "OrderRepository") in names
    assert ("method", "Handler.CreateOrder") in names
    assert ("function", "RegisterRoutes") in names
    assert ("route", "POST /orders") in names

from __future__ import annotations

import ast
from pathlib import Path

from impact_agent.models import CodeSymbol


HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def analyze_python_file(file_path: str | Path, repo_relative_path: str) -> list[CodeSymbol]:
    path = Path(file_path)
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    symbols: list[CodeSymbol] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            symbols.append(
                CodeSymbol(
                    path=repo_relative_path,
                    name=node.name,
                    kind="class",
                    line=node.lineno,
                    metadata={},
                )
            )
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(
                CodeSymbol(
                    path=repo_relative_path,
                    name=node.name,
                    kind="function",
                    line=node.lineno,
                    metadata={},
                )
            )
            symbols.extend(_routes_for_function(node, repo_relative_path))

    return symbols


def _routes_for_function(node: ast.FunctionDef | ast.AsyncFunctionDef, repo_relative_path: str) -> list[CodeSymbol]:
    routes: list[CodeSymbol] = []
    for decorator in node.decorator_list:
        route = _route_from_decorator(decorator)
        if route:
            routes.append(
                CodeSymbol(
                    path=repo_relative_path,
                    name=route,
                    kind="route",
                    line=node.lineno,
                    metadata={"handler": node.name},
                )
            )
    return routes


def _route_from_decorator(decorator: ast.AST) -> str | None:
    if not isinstance(decorator, ast.Call):
        return None
    if not isinstance(decorator.func, ast.Attribute):
        return None
    method = decorator.func.attr.lower()
    if method not in HTTP_METHODS:
        return None
    if not decorator.args:
        return None
    first = decorator.args[0]
    if not isinstance(first, ast.Constant) or not isinstance(first.value, str):
        return None
    return f"{method.upper()} {first.value}"

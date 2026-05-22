from __future__ import annotations

import re
from pathlib import Path

from impact_agent.models import CodeSymbol


PACKAGE_RE = re.compile(r"^\s*package\s+(\w+)")
STRUCT_RE = re.compile(r"^\s*type\s+(\w+)\s+struct\s*\{")
INTERFACE_RE = re.compile(r"^\s*type\s+(\w+)\s+interface\s*\{")
FUNC_RE = re.compile(r"^\s*func\s+(\w+)\s*\(")
METHOD_RE = re.compile(r"^\s*func\s+\(\s*\w+\s+\*?(\w+)\s*\)\s+(\w+)\s*\(")
ROUTE_RE = re.compile(r"\.(GET|POST|PUT|PATCH|DELETE)\s*\(\s*\"([^\"]+)\"")


def analyze_go_file(file_path: str | Path, repo_relative_path: str) -> list[CodeSymbol]:
    path = Path(file_path)
    symbols: list[CodeSymbol] = []

    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        package_match = PACKAGE_RE.match(line)
        if package_match:
            symbols.append(_symbol(repo_relative_path, package_match.group(1), "package", line_number))

        struct_match = STRUCT_RE.match(line)
        if struct_match:
            symbols.append(_symbol(repo_relative_path, struct_match.group(1), "struct", line_number))

        interface_match = INTERFACE_RE.match(line)
        if interface_match:
            symbols.append(_symbol(repo_relative_path, interface_match.group(1), "interface", line_number))

        method_match = METHOD_RE.match(line)
        if method_match:
            receiver, name = method_match.groups()
            symbols.append(_symbol(repo_relative_path, f"{receiver}.{name}", "method", line_number))
            continue

        function_match = FUNC_RE.match(line)
        if function_match:
            symbols.append(_symbol(repo_relative_path, function_match.group(1), "function", line_number))

        route_match = ROUTE_RE.search(line)
        if route_match:
            method, route = route_match.groups()
            symbols.append(_symbol(repo_relative_path, f"{method} {route}", "route", line_number))

    return symbols


def _symbol(path: str, name: str, kind: str, line: int) -> CodeSymbol:
    return CodeSymbol(path=path, name=name, kind=kind, line=line, metadata={})

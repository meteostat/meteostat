"""
The interfaces don't call the library directly, and the core doesn't depend
on FastAPI or FastMCP
"""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parent.parent / "meteostat_api"

FORBIDDEN = {
    "http": {"meteostat", "fastmcp", "mcp"},
    "mcp": {"meteostat", "fastapi", "starlette"},
    "core": {"fastapi", "fastmcp", "mcp", "starlette"},
    "sources": {"fastapi", "fastmcp", "mcp", "starlette"},
}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module.split(".")[0])
    return modules


@pytest.mark.parametrize("package", sorted(FORBIDDEN))
def test_layers(package):
    files = list((PACKAGE / package).rglob("*.py"))
    assert files

    for path in files:
        forbidden = _imports(path) & FORBIDDEN[package]
        assert not forbidden, f"{path.relative_to(PACKAGE)} imports {forbidden}"

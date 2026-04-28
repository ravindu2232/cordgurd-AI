"""Static-analysis tool — owned by R.M.M.P. Bandara (IT22249166).

Powers the CodeQualityAgent. Parses a Python file's AST and produces a
deterministic feature matrix (complexity, missing docstrings, long functions,
unused imports, magic numbers). The agent reasons over this matrix to produce
:class:`Finding` records.

Deterministic analysis keeps the SLM honest: findings must cite facts the tool
actually surfaced, which prevents hallucinated line numbers.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from app.logging_utils import trace_tool_call


class _ComplexityVisitor(ast.NodeVisitor):
    """Compute cyclomatic complexity for each function / method node."""

    def __init__(self) -> None:
        self.scores: dict[str, int] = {}
        self._stack: list[tuple[str, int]] = []

    def _enter(self, name: str) -> None:
        self._stack.append((name, 1))

    def _leave(self) -> None:
        name, score = self._stack.pop()
        self.scores[name] = score

    def _bump(self, amount: int = 1) -> None:
        if self._stack:
            name, score = self._stack[-1]
            self._stack[-1] = (name, score + amount)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._enter(f"{node.name}:{node.lineno}")
        self.generic_visit(node)
        self._leave()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._enter(f"{node.name}:{node.lineno}")
        self.generic_visit(node)
        self._leave()

    def visit_If(self, node: ast.If) -> None:  # noqa: N802
        self._bump()
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:  # noqa: N802
        self._bump()
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:  # noqa: N802
        self._bump()
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:  # noqa: N802
        self._bump(len(node.values) - 1)
        self.generic_visit(node)

    def visit_Try(self, node: ast.Try) -> None:  # noqa: N802
        self._bump(len(node.handlers))
        self.generic_visit(node)


def analyze_python_file(file_path: str) -> dict[str, Any]:
    """Run deterministic static analysis on a single Python source file.

    Args:
        file_path: Absolute or CWD-relative path to a ``.py`` file.

    Returns:
        A dict with keys:

          * ``file`` (str): the input path.
          * ``loc`` (int): non-blank lines of code.
          * ``functions`` (list[dict]): per-function name, line, length,
            missing_docstring flag, and cyclomatic complexity.
          * ``missing_module_docstring`` (bool).
          * ``unused_imports`` (list[dict]): name + line number.
          * ``magic_numbers`` (list[dict]): numeric literal + line number.
          * ``parse_error`` (str | None): syntax error message, if any.

    Raises:
        FileNotFoundError: If ``file_path`` does not exist.
        ValueError: If the file is not a ``.py`` source file.
    """
    path = Path(file_path).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if path.suffix.lower() != ".py":
        raise ValueError(f"Expected a .py file, got: {path.suffix}")

    source = path.read_text(encoding="utf-8", errors="ignore")
    loc = sum(1 for line in source.splitlines() if line.strip())

    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        trace_tool_call(
            "static_analysis.analyze_python_file",
            {"file_path": str(path)},
            f"parse error: {exc.msg}",
        )
        return {
            "file": str(path),
            "loc": loc,
            "functions": [],
            "missing_module_docstring": True,
            "unused_imports": [],
            "magic_numbers": [],
            "parse_error": f"{exc.msg} at line {exc.lineno}",
        }

    complexity = _ComplexityVisitor()
    complexity.visit(tree)

    functions: list[dict[str, Any]] = []
    imported_names: dict[str, int] = {}
    used_names: set[str] = set()
    magic_numbers: list[dict[str, Any]] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
            functions.append(
                {
                    "name": node.name,
                    "line": node.lineno,
                    "length": end_line - node.lineno + 1,
                    "missing_docstring": ast.get_docstring(node) is None,
                    "complexity": complexity.scores.get(
                        f"{node.name}:{node.lineno}", 1
                    ),
                }
            )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imported_names[alias.asname or alias.name.split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imported_names[alias.asname or alias.name] = node.lineno
        elif isinstance(node, ast.Name):
            used_names.add(node.id)
        elif isinstance(node, ast.Attribute):
            base = node
            while isinstance(base, ast.Attribute):
                base = base.value
            if isinstance(base, ast.Name):
                used_names.add(base.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            if node.value not in (0, 1, -1, 2, 10, 100, 1000) and not isinstance(node.value, bool):
                magic_numbers.append({"value": node.value, "line": node.lineno})

    unused_imports = [
        {"name": name, "line": line}
        for name, line in imported_names.items()
        if name not in used_names
    ]

    result: dict[str, Any] = {
        "file": str(path),
        "loc": loc,
        "functions": functions,
        "missing_module_docstring": ast.get_docstring(tree) is None,
        "unused_imports": unused_imports,
        "magic_numbers": magic_numbers[:20],
        "parse_error": None,
    }
    trace_tool_call(
        "static_analysis.analyze_python_file",
        {"file_path": str(path)},
        f"{len(functions)} funcs, {len(unused_imports)} unused imports, {len(magic_numbers)} magic nums",
    )
    return result

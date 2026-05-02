"""Repo-scanning tool — owned by P.A.R.B. Subasingha (IT22098450, Leader).

Powers the PlannerAgent. Walks a target directory, classifies every file
(source / test / config / docs / other), computes a stable SHA-1 content hash,
and returns structured metadata the Planner uses to build its review plan.

The Planner cannot "hallucinate" files it has not seen because every
downstream agent is pinned to the exact paths this tool returns.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from app.logging_utils import trace_tool_call
from app.state import FileEntry

Category = Literal["source", "test", "config", "docs", "other"]

_LANGUAGE_BY_EXT: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".sh": "shell",
}

_CONFIG_NAMES: set[str] = {
    "requirements.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "package.json",
    "tsconfig.json",
    "dockerfile",
    ".env",
    ".env.example",
}

_SKIP_DIRS: set[str] = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "logs",
}


def _classify(path: Path) -> Category:
    """Return the rubric category for a single file path."""
    name = path.name.lower()
    parts_lower = [p.lower() for p in path.parts]

    if name in _CONFIG_NAMES or name.endswith((".yml", ".yaml", ".toml", ".ini", ".cfg")):
        return "config"
    if name.endswith((".md", ".rst", ".txt")):
        return "docs"
    if "test" in parts_lower or name.startswith("test_") or name.endswith("_test.py"):
        return "test"
    if path.suffix.lower() in _LANGUAGE_BY_EXT:
        return "source"
    return "other"


def _sha1(path: Path) -> str:
    """Return the SHA-1 hex digest of a file's raw bytes."""
    h = hashlib.sha1()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _count_loc(path: Path) -> int:
    """Count non-blank, non-whitespace-only lines in a text file."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0
    return sum(1 for line in text.splitlines() if line.strip())


def scan_repository(target_path: str, max_files: int = 100) -> list[FileEntry]:
    """Walk ``target_path`` and return classified ``FileEntry`` records.

    Args:
        target_path: Filesystem path to the repository or directory to scan.
        max_files: Safety cap on how many files to return (oldest wins).

    Returns:
        A list of :class:`FileEntry` — one per discovered file — sorted
        alphabetically by path for deterministic downstream behavior.

    Raises:
        FileNotFoundError: If ``target_path`` does not exist.
        NotADirectoryError: If ``target_path`` exists but is not a directory.
    """
    root = Path(target_path).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Target path is not a directory: {root}")

    entries: list[FileEntry] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in _SKIP_DIRS for part in path.parts):
            continue
        if path.stat().st_size > 512_000:
            continue
        rel = path.relative_to(root).as_posix()
        entry = FileEntry(
            path=rel,
            language=_LANGUAGE_BY_EXT.get(path.suffix.lower(), "unknown"),
            loc=_count_loc(path),
            sha1=_sha1(path),
            category=_classify(path),
        )
        entries.append(entry)
        if len(entries) >= max_files:
            break

    trace_tool_call(
        "repo_scanner.scan_repository",
        {"target_path": str(root), "max_files": max_files},
        f"scanned {len(entries)} files",
    )
    return entries

"""Shared pytest fixtures for the unified CodeGuardian testing harness."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def samples_dir() -> Path:
    """Absolute path to the bundled vulnerable sample app."""
    return ROOT / "samples" / "vulnerable_app"


@pytest.fixture(scope="session")
def auth_file(samples_dir: Path) -> Path:
    return samples_dir / "auth.py"


@pytest.fixture(scope="session")
def api_file(samples_dir: Path) -> Path:
    return samples_dir / "api.py"


@pytest.fixture(scope="session")
def utils_file(samples_dir: Path) -> Path:
    return samples_dir / "utils.py"

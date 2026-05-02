"""Centralized configuration loaded from environment variables.

All runtime knobs live here so agents, tools, and tests pull from one source
of truth. No secrets are required — the system is fully local.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the MAS."""

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    planner_model: str = os.getenv("PLANNER_MODEL", "qwen2.5:14b")
    quality_model: str = os.getenv("QUALITY_MODEL", "qwen2.5-coder:7b")
    security_model: str = os.getenv("SECURITY_MODEL", "qwen2.5-coder:7b")
    report_model: str = os.getenv("REPORT_MODEL", "qwen2.5:14b")
    judge_model: str = os.getenv("JUDGE_MODEL", "qwen2.5:14b")

    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / os.getenv("LOG_DIR", "logs")
    )
    report_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / os.getenv("REPORT_DIR", "reports")
    )

    max_files_to_review: int = int(os.getenv("MAX_FILES_TO_REVIEW", "25"))
    temperature: float = float(os.getenv("TEMPERATURE", "0.1"))

    def ensure_dirs(self) -> None:
        """Create log and report directories if they don't exist."""
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)


SETTINGS = Settings()
SETTINGS.ensure_dirs()

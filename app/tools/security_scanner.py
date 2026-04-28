"""Security-scanning tool — owned by R.H.F. Hamna (IT22516916).

Powers the SecurityAgent. Performs a deterministic pass over Python source
looking for OWASP-style issues: hardcoded secrets, SQL injection via string
concatenation/f-strings, dangerous ``eval``/``exec`` usage, unsafe
deserialization (``pickle.loads``/``yaml.load``), shell=True subprocess calls,
and weak cryptographic primitives (MD5, SHA1, DES).

Pattern hits are raw evidence; the SecurityAgent LLM maps each hit to an
OWASP category, severity, and fix suggestion. That split keeps recall high
(regex never misses a known pattern) while letting the agent add reasoning.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.logging_utils import trace_tool_call


class _Rule:
    """One regex-based security rule."""

    __slots__ = ("rule_id", "title", "pattern", "severity", "owasp")

    def __init__(
        self,
        rule_id: str,
        title: str,
        pattern: str,
        severity: str,
        owasp: str,
    ) -> None:
        self.rule_id = rule_id
        self.title = title
        self.pattern = re.compile(pattern)
        self.severity = severity
        self.owasp = owasp


_RULES: tuple[_Rule, ...] = (
    _Rule(
        "SEC001",
        "Hardcoded password or secret",
        r"(?i)(password|passwd|secret|api[_-]?key|token|access[_-]?key)\s*=\s*['\"][^'\"]{4,}['\"]",
        "HIGH",
        "A07:2021 Identification and Authentication Failures",
    ),
    _Rule(
        "SEC002",
        "AWS access key pattern",
        r"AKIA[0-9A-Z]{16}",
        "CRITICAL",
        "A02:2021 Cryptographic Failures",
    ),
    _Rule(
        "SEC003",
        "Use of eval() on untrusted input",
        r"\beval\s*\(",
        "CRITICAL",
        "A03:2021 Injection",
    ),
    _Rule(
        "SEC004",
        "Use of exec() on untrusted input",
        r"\bexec\s*\(",
        "CRITICAL",
        "A03:2021 Injection",
    ),
    _Rule(
        "SEC005",
        "Unsafe pickle deserialization",
        r"pickle\.loads?\s*\(",
        "HIGH",
        "A08:2021 Software and Data Integrity Failures",
    ),
    _Rule(
        "SEC006",
        "Unsafe yaml.load (use safe_load)",
        r"yaml\.load\s*\((?![^)]*Loader\s*=\s*yaml\.SafeLoader)",
        "HIGH",
        "A08:2021 Software and Data Integrity Failures",
    ),
    _Rule(
        "SEC007",
        "subprocess call with shell=True",
        r"subprocess\.[A-Za-z_]+\([^)]*shell\s*=\s*True",
        "HIGH",
        "A03:2021 Injection",
    ),
    _Rule(
        "SEC008",
        "SQL query built by string concatenation",
        r"(?i)(SELECT|INSERT|UPDATE|DELETE)\s.+['\"]\s*\+",
        "HIGH",
        "A03:2021 Injection",
    ),
    _Rule(
        "SEC009",
        "SQL query built by f-string",
        r"(?i)f['\"].*(SELECT|INSERT|UPDATE|DELETE)\s.+\{",
        "HIGH",
        "A03:2021 Injection",
    ),
    _Rule(
        "SEC010",
        "Weak hash algorithm MD5",
        r"hashlib\.md5\s*\(",
        "MEDIUM",
        "A02:2021 Cryptographic Failures",
    ),
    _Rule(
        "SEC011",
        "Weak hash algorithm SHA1",
        r"hashlib\.sha1\s*\(",
        "MEDIUM",
        "A02:2021 Cryptographic Failures",
    ),
    _Rule(
        "SEC012",
        "HTTP request with SSL verification disabled",
        r"verify\s*=\s*False",
        "MEDIUM",
        "A02:2021 Cryptographic Failures",
    ),
    _Rule(
        "SEC013",
        "Debug mode enabled in production entrypoint",
        r"(?i)debug\s*=\s*True",
        "LOW",
        "A05:2021 Security Misconfiguration",
    ),
)


def scan_file_for_vulnerabilities(file_path: str) -> list[dict[str, Any]]:
    """Scan a single source file for known-bad patterns.

    Args:
        file_path: Path to the source file to scan.

    Returns:
        A list of dicts, one per finding, each with keys ``rule_id``, ``title``,
        ``line``, ``snippet``, ``severity``, ``owasp``. An empty list means no
        patterns matched (not that the file is secure — just that no known
        signature fired).

    Raises:
        FileNotFoundError: If ``file_path`` does not exist.
    """
    path = Path(file_path).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    findings: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return findings

    for idx, line in enumerate(lines, start=1):
        if line.lstrip().startswith("#"):
            continue
        for rule in _RULES:
            if rule.pattern.search(line):
                findings.append(
                    {
                        "rule_id": rule.rule_id,
                        "title": rule.title,
                        "line": idx,
                        "snippet": line.strip()[:200],
                        "severity": rule.severity,
                        "owasp": rule.owasp,
                    }
                )

    trace_tool_call(
        "security_scanner.scan_file_for_vulnerabilities",
        {"file_path": str(path)},
        f"{len(findings)} pattern hits",
    )
    return findings

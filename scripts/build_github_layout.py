"""Build the github/ snapshot layout — one merged main + four per-member
folders, each with cumulative per-day commit folders.

Run from project root:
    python scripts/build_github_layout.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GITHUB = ROOT / "github"

EXCLUDE_TOPLEVEL = {".env", ".venv", ".pytest_cache", "logs", "reports", "github", "__pycache__"}
EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".venv"}


def _copy(src: Path, dst: Path) -> None:
    if src.is_dir():
        for child in src.iterdir():
            if child.name in EXCLUDE_DIRS:
                continue
            _copy(child, dst / child.name)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def copy_paths(paths: list[str], dest: Path) -> None:
    """Copy each given path (relative to ROOT) into dest preserving structure."""
    for rel in paths:
        src = ROOT / rel
        if not src.exists():
            print(f"  [skip] missing: {rel}")
            continue
        target = dest / rel
        _copy(src, target)


def write_commit_msg(folder: Path, day: int, branch: str, msg: str, files: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "COMMIT_MESSAGE.md").write_text(
        f"# Commit {day} on branch `{branch}`\n\n"
        f"**Message:** {msg}\n\n"
        f"**Files added/changed:**\n\n" +
        "\n".join(f"- `{f}`" for f in files) + "\n",
        encoding="utf-8",
    )


# ----------------------------------------------------------------------------
# Per-member commit plan (cumulative — each folder is a working snapshot)
# ----------------------------------------------------------------------------

RAVI_COMMITS = [
    {
        "msg": "chore: bootstrap project skeleton",
        "files": ["README.md", "requirements.txt", ".env.example", ".gitignore", "pytest.ini"],
    },
    {
        "msg": "feat(state): typed GraphState with Pydantic models + settings",
        "files": ["app/__init__.py", "app/config.py", "app/state.py"],
    },
    {
        "msg": "feat(infra): Rich logging, JSONL tracing, LLM helpers, graph wiring",
        "files": ["app/logging_utils.py", "app/llm.py", "app/graph.py"],
    },
    {
        "msg": "feat(planner): PlannerAgent + repo_scanner tool + prompt",
        "files": [
            "app/agents/__init__.py",
            "app/agents/planner_agent.py",
            "app/tools/__init__.py",
            "app/tools/repo_scanner.py",
            "app/prompts/planner.md",
        ],
    },
    {
        "msg": "test(planner): unit tests, sample vulnerable app, CLI entry",
        "files": [
            "main.py",
            "tests/__init__.py",
            "tests/conftest.py",
            "tests/test_planner_agent.py",
            "samples/vulnerable_app/__init__.py",
            "samples/vulnerable_app/api.py",
            "samples/vulnerable_app/auth.py",
            "samples/vulnerable_app/utils.py",
            "individual/IT22098450_Subasingha/README.md",
            "individual/IT22098450_Subasingha/agent.py",
            "individual/IT22098450_Subasingha/tool.py",
            "individual/IT22098450_Subasingha/test_agent.py",
        ],
    },
]

MALITH_COMMITS = [
    {
        "msg": "feat(quality): system prompt for CodeQualityAgent",
        "files": ["app/prompts/quality.md"],
    },
    {
        "msg": "feat(quality): AST-based static_analysis tool (cyclomatic complexity, docstrings, imports, magic numbers)",
        "files": ["app/tools/static_analysis.py"],
    },
    {
        "msg": "feat(quality): CodeQualityAgent with deterministic fallback",
        "files": ["app/agents/code_quality_agent.py"],
    },
    {
        "msg": "test(quality): 8 unit tests + individual folder",
        "files": [
            "tests/test_code_quality_agent.py",
            "individual/IT22249166_Bandara/README.md",
            "individual/IT22249166_Bandara/agent.py",
            "individual/IT22249166_Bandara/tool.py",
            "individual/IT22249166_Bandara/test_agent.py",
        ],
    },
]

HMN_COMMITS = [
    {
        "msg": "feat(security): system prompt + SecurityAgent skeleton",
        "files": ["app/prompts/security.md", "app/agents/security_agent.py"],
    },
    {
        "msg": "feat(security): 13-rule OWASP regex scanner (security_scanner)",
        "files": ["app/tools/security_scanner.py"],
    },
    {
        "msg": "test(security): 10 unit tests + individual folder",
        "files": [
            "tests/test_security_agent.py",
            "individual/IT22516916_Hamna/README.md",
            "individual/IT22516916_Hamna/agent.py",
            "individual/IT22516916_Hamna/tool.py",
            "individual/IT22516916_Hamna/test_agent.py",
        ],
    },
]

NIM_COMMITS = [
    {
        "msg": "feat(report): system prompt + ReportAgent",
        "files": ["app/prompts/report.md", "app/agents/report_agent.py"],
    },
    {
        "msg": "feat(report): report_generator tool — aggregate, render Markdown + JSON",
        "files": ["app/tools/report_generator.py"],
    },
    {
        "msg": "test(report): unit + integration tests, evaluation harness, individual folder",
        "files": [
            "tests/test_report_agent.py",
            "tests/test_integration.py",
            "evaluation/__init__.py",
            "evaluation/llm_judge.py",
            "evaluation/property_tests.py",
            "individual/IT22078582_Gunasena/README.md",
            "individual/IT22078582_Gunasena/agent.py",
            "individual/IT22078582_Gunasena/tool.py",
            "individual/IT22078582_Gunasena/test_agent.py",
        ],
    },
]

MEMBERS = {
    "ravi_bro":   {"name": "P.A.R.B. Subasingha (IT22098450) - Team Leader",        "commits": RAVI_COMMITS},
    "malith_bro": {"name": "R.M.M.P. Bandara (IT22249166) - Code Quality Engineer", "commits": MALITH_COMMITS},
    "hmn_bro":    {"name": "R.H.F. Hamna (IT22516916) - Security Engineer",         "commits": HMN_COMMITS},
    "nim_bro":    {"name": "R.M.K.N. Gunasena (IT22078582) - Reporting Engineer",   "commits": NIM_COMMITS},
}


def build_main() -> None:
    """Copy the full merged project into github/main/."""
    main_dir = GITHUB / "main"
    if main_dir.exists():
        shutil.rmtree(main_dir)
    main_dir.mkdir(parents=True, exist_ok=True)

    for entry in ROOT.iterdir():
        if entry.name in EXCLUDE_TOPLEVEL or entry.name.startswith("."):
            # still copy a few useful dotfiles
            if entry.name in {".env.example", ".gitignore"}:
                pass
            else:
                continue
        _copy(entry, main_dir / entry.name)
    print(f"  built github/main/  ({sum(1 for _ in main_dir.rglob('*') if _.is_file())} files)")


def build_member(branch: str, info: dict) -> None:
    """Build cumulative per-commit folders for one member."""
    member_dir = GITHUB / branch
    if member_dir.exists():
        shutil.rmtree(member_dir)
    member_dir.mkdir(parents=True, exist_ok=True)

    # branch-level README
    (member_dir / "README.md").write_text(
        f"# Branch: `{branch}`\n\n"
        f"**Owner:** {info['name']}\n\n"
        f"**Commits on this branch:** {len(info['commits'])}\n\n"
        + "\n".join(
            f"- `{i+1}_commit/` - {c['msg']}" for i, c in enumerate(info['commits'])
        )
        + "\n\n"
        "Each numbered folder is a **cumulative working snapshot** of the branch "
        "at that commit. Day 1 holds only the first commit's files; day 2 holds "
        "everything from day 1 plus the new files from commit 2; and so on. "
        "On the final commit the branch is rebased onto `main` and merged.\n",
        encoding="utf-8",
    )

    cumulative: list[str] = []
    for day, commit in enumerate(info["commits"], start=1):
        commit_dir = member_dir / f"{day}_commit"
        commit_dir.mkdir(parents=True, exist_ok=True)
        cumulative.extend(commit["files"])
        copy_paths(cumulative, commit_dir)
        write_commit_msg(commit_dir, day, branch, commit["msg"], commit["files"])
        print(f"  built github/{branch}/{day}_commit/  (+{len(commit['files'])} new -> {len(cumulative)} total)")


def main() -> None:
    if GITHUB.exists():
        shutil.rmtree(GITHUB)
    GITHUB.mkdir(parents=True, exist_ok=True)

    print("Building github/main/ (full merged project)...")
    build_main()

    for branch, info in MEMBERS.items():
        print(f"\nBuilding github/{branch}/  ({info['name']})")
        build_member(branch, info)

    # Top-level README explaining the layout
    (GITHUB / "README.md").write_text(
        "# CTSE A2 - GitHub Branch Snapshot\n\n"
        "This folder mirrors how the CodeGuardian project would appear across\n"
        "five GitHub branches over a 5-day work cycle.\n\n"
        "| Folder | Owner | Commits | Purpose |\n"
        "|--------|-------|---------|---------|\n"
        "| `main/`        | All team members           | merged | Full integrated project |\n"
        "| `ravi_bro/`    | Subasingha (IT22098450)    | 5      | Infrastructure + Planner agent |\n"
        "| `malith_bro/`  | Bandara (IT22249166)       | 4      | Code Quality agent |\n"
        "| `hmn_bro/`     | Hamna (IT22516916)         | 3      | Security agent |\n"
        "| `nim_bro/`     | Gunasena (IT22078582)      | 3      | Report agent + evaluation |\n\n"
        "Each member folder contains numbered `N_commit/` folders. Each is a\n"
        "cumulative working snapshot of that branch on day N. After the final\n"
        "commit on each branch, the work is merged into `main`.\n",
        encoding="utf-8",
    )

    print("\nDone. github/ layout ready.")


if __name__ == "__main__":
    main()

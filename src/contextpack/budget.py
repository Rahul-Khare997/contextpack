"""Token-budget-aware file ranking and trimming.

When the packed output would exceed ``--max-tokens``, contextpack does NOT
truncate files mid-content. Instead it ranks whole files by how useful they are
likely to be as LLM context, keeps the most useful until the budget is spent,
and reports exactly which files were dropped.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from .walker import FileEntry

# Higher score == more important == kept first.
_DOC_NAMES = {"readme", "readme.md", "index.md", "overview.md"}
_MANIFESTS = {
    "pyproject.toml", "package.json", "cargo.toml", "go.mod", "pom.xml",
    "build.gradle", "gemfile", "requirements.txt", "setup.py", "setup.cfg",
}
_SOURCE_EXT = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".rb",
    ".c", ".h", ".cpp", ".cs", ".kt", ".swift", ".php", ".scala", ".sh",
}


def _ext(path: str) -> str:
    i = path.rfind(".")
    return path[i:].lower() if i >= 0 else ""


def priority(entry: FileEntry) -> float:
    """Heuristic importance score for a file (higher = keep sooner)."""
    name = entry.path.rsplit("/", 1)[-1].lower()
    depth = entry.path.count("/")
    ext = _ext(entry.path)

    if name in _DOC_NAMES or name == "readme":
        base = 100.0
    elif name in _MANIFESTS:
        base = 70.0
    elif "/test" in f"/{entry.path.lower()}" or name.startswith("test") \
            or ext in {".snap"} or "fixtures/" in entry.path.lower():
        base = 25.0            # tests/fixtures: useful but lowest source tier
    elif ext in _SOURCE_EXT:
        base = 60.0
    elif ext in {".md", ".rst", ".txt"}:
        base = 45.0
    else:
        base = 35.0

    base -= depth * 2.0                       # prefer shallower files
    if entry.tokens > 4000:                   # penalize very large files
        base -= (entry.tokens - 4000) / 1000.0
    return base


def apply_budget(
    entries: List[FileEntry], max_tokens: int | None
) -> Tuple[List[FileEntry], List[FileEntry]]:
    """Return (kept, dropped). If ``max_tokens`` is None, keep everything.

    Files are considered in descending priority; a file is kept if it still
    fits the remaining budget, otherwise dropped. Kept files are returned in
    the original path order for a stable, readable output.
    """
    for e in entries:
        e.priority = priority(e)

    if max_tokens is None:
        return list(entries), []

    ranked = sorted(entries, key=lambda e: (-e.priority, e.path))
    kept: List[FileEntry] = []
    dropped: List[FileEntry] = []
    running = 0
    for e in ranked:
        if running + e.tokens <= max_tokens:
            kept.append(e)
            running += e.tokens
        else:
            dropped.append(e)

    kept.sort(key=lambda e: e.path)
    dropped.sort(key=lambda e: e.path)
    return kept, dropped


@dataclass
class BudgetReport:
    kept_tokens: int
    dropped_tokens: int
    dropped_paths: List[str]

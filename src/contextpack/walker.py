"""Directory walking with ignore rules and binary detection.

Pure standard library. Respects a set of sensible default ignores, plus any
``.gitignore`` and ``.contextpackignore`` found at the root. Binary files are
detected and skipped so the packed output stays clean and text-only.
"""
from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass, field
from typing import List, Optional

# Directories we never want to pack, regardless of ignore files.
DEFAULT_IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env",
    "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "dist", "build", ".next", ".nuxt", ".cache", ".idea", ".vscode",
    "target", "vendor", ".terraform",
}

# File globs ignored by default (noise, not usually worth the tokens).
DEFAULT_IGNORE_FILES = {
    "*.lock", "*.min.js", "*.min.css", "*.map", "*.png", "*.jpg", "*.jpeg",
    "*.gif", "*.svg", "*.ico", "*.pdf", "*.zip", "*.gz", "*.tar", "*.exe",
    "*.dll", "*.so", "*.dylib", "*.pyc", "*.woff", "*.woff2", "*.ttf",
    ".DS_Store",
}

_BINARY_SNIFF_BYTES = 8192


@dataclass
class FileEntry:
    """A single text file selected for packing."""

    path: str          # relative to the walked root, POSIX-style
    abspath: str
    size: int
    text: str
    tokens: int = 0
    redactions: int = 0
    priority: float = field(default=0.0, repr=False)


def _load_ignore_file(root: str, name: str) -> List[str]:
    fp = os.path.join(root, name)
    patterns: List[str] = []
    if not os.path.isfile(fp):
        return patterns
    try:
        with open(fp, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("!"):
                    continue  # comments, blanks, negations (unsupported) skipped
                patterns.append(line.rstrip("/"))
    except OSError:
        pass
    return patterns


def _matches_ignore(rel_path: str, base: str, patterns: List[str]) -> bool:
    """A deliberately simple .gitignore-style matcher (globs, dirs, basenames)."""
    for pat in patterns:
        anchored = pat.startswith("/")
        p = pat.lstrip("/")
        if fnmatch.fnmatch(base, p):
            return True
        if fnmatch.fnmatch(rel_path, p):
            return True
        if not anchored and fnmatch.fnmatch(rel_path, f"*/{p}"):
            return True
        # directory prefix match, e.g. pattern "docs" ignoring "docs/x.md"
        if rel_path == p or rel_path.startswith(p + "/"):
            return True
    return False


def _is_binary(abspath: str) -> tuple[bool, str]:
    """Return (is_binary, decoded_text). Text is only valid when not binary."""
    try:
        with open(abspath, "rb") as fh:
            chunk = fh.read(_BINARY_SNIFF_BYTES)
    except OSError:
        return True, ""
    if b"\x00" in chunk:
        return True, ""
    try:
        with open(abspath, "r", encoding="utf-8") as fh:
            return False, fh.read()
    except (UnicodeDecodeError, OSError):
        return True, ""


def walk(
    root: str,
    includes: Optional[List[str]] = None,
    excludes: Optional[List[str]] = None,
    respect_gitignore: bool = True,
) -> List[FileEntry]:
    """Walk ``root`` and return text ``FileEntry`` objects, sorted by path."""
    root = os.path.abspath(root)
    includes = includes or []
    excludes = list(excludes or [])
    ignore_patterns: List[str] = []
    if respect_gitignore:
        ignore_patterns += _load_ignore_file(root, ".gitignore")
    ignore_patterns += _load_ignore_file(root, ".contextpackignore")

    entries: List[FileEntry] = []
    for dirpath, dirnames, filenames in os.walk(root):
        # prune ignored directories in-place so os.walk skips them
        dirnames[:] = [
            d for d in dirnames
            if d not in DEFAULT_IGNORE_DIRS
            and not _matches_ignore(
                os.path.relpath(os.path.join(dirpath, d), root).replace(os.sep, "/"),
                d, ignore_patterns,
            )
        ]
        for fn in filenames:
            abspath = os.path.join(dirpath, fn)
            rel = os.path.relpath(abspath, root).replace(os.sep, "/")

            if any(fnmatch.fnmatch(fn, g) for g in DEFAULT_IGNORE_FILES):
                continue
            if _matches_ignore(rel, fn, ignore_patterns):
                continue
            if excludes and any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(fn, g) for g in excludes):
                continue
            if includes and not any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(fn, g) for g in includes):
                continue

            try:
                size = os.path.getsize(abspath)
            except OSError:
                continue
            is_bin, text = _is_binary(abspath)
            if is_bin:
                continue
            entries.append(FileEntry(path=rel, abspath=abspath, size=size, text=text))

    entries.sort(key=lambda e: e.path)
    return entries

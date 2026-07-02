"""Render selected files into an LLM-ready document (Markdown / XML / plain)."""
from __future__ import annotations

from typing import Dict, List

from .walker import FileEntry

_LANG = {
    ".py": "python", ".js": "javascript", ".jsx": "jsx", ".ts": "typescript",
    ".tsx": "tsx", ".go": "go", ".rs": "rust", ".java": "java", ".rb": "ruby",
    ".c": "c", ".h": "c", ".cpp": "cpp", ".cs": "csharp", ".kt": "kotlin",
    ".swift": "swift", ".php": "php", ".sh": "bash", ".md": "markdown",
    ".json": "json", ".yml": "yaml", ".yaml": "yaml", ".toml": "toml",
    ".html": "html", ".css": "css", ".sql": "sql",
}


def _lang(path: str) -> str:
    i = path.rfind(".")
    return _LANG.get(path[i:].lower(), "") if i >= 0 else ""


def build_tree(paths: List[str]) -> str:
    """Render a sorted list of relative paths as an indented ASCII tree."""
    root: Dict[str, dict] = {}
    for p in paths:
        node = root
        for part in p.split("/"):
            node = node.setdefault(part, {})

    lines: List[str] = []

    def _render(node: Dict[str, dict], prefix: str) -> None:
        items = sorted(node.items(), key=lambda kv: (not bool(kv[1]), kv[0]))
        for i, (name, child) in enumerate(items):
            last = i == len(items) - 1
            branch = "└── " if last else "├── "
            lines.append(prefix + branch + name + ("/" if child else ""))
            if child:
                _render(child, prefix + ("    " if last else "│   "))

    _render(root, "")
    return "\n".join(lines)


def render(
    kept: List[FileEntry],
    fmt: str,
    *,
    root_name: str,
    total_tokens: int,
    redactions: int,
    dropped_paths: List[str],
    dropped_tokens: int,
    estimator: str,
) -> str:
    tree = build_tree([e.path for e in kept])
    parts: List[str] = []

    header_lines = [
        f"Repository: {root_name}",
        f"Files packed: {len(kept)}  |  Est. tokens: {total_tokens:,} ({estimator})"
        f"  |  Secrets redacted: {redactions}",
    ]
    if dropped_paths:
        header_lines.append(
            f"Dropped {len(dropped_paths)} file(s) (~{dropped_tokens:,} tokens) to fit budget:"
        )
        header_lines += [f"  - {p}" for p in dropped_paths]

    if fmt == "xml":
        parts.append("<context>")
        parts.append("  <summary>")
        for h in header_lines:
            parts.append(f"    {h}")
        parts.append("  </summary>")
        parts.append("  <file_tree>")
        parts.append(tree)
        parts.append("  </file_tree>")
        for e in kept:
            parts.append(f'  <file path="{e.path}" tokens="{e.tokens}">')
            parts.append(e.text.rstrip("\n"))
            parts.append("  </file>")
        parts.append("</context>")
        return "\n".join(parts) + "\n"

    if fmt == "plain":
        parts.append("=" * 70)
        parts += header_lines
        parts.append("=" * 70)
        parts.append("File tree:")
        parts.append(tree)
        parts.append("=" * 70)
        for e in kept:
            parts.append(f"----- BEGIN {e.path} -----")
            parts.append(e.text.rstrip("\n"))
            parts.append(f"----- END {e.path} -----")
            parts.append("")
        return "\n".join(parts) + "\n"

    # default: markdown
    parts.append("# Packed context")
    parts.append("")
    parts.append("> " + "  \n> ".join(header_lines))
    parts.append("")
    parts.append("## File tree")
    parts.append("")
    parts.append("```")
    parts.append(tree)
    parts.append("```")
    parts.append("")
    parts.append("## Files")
    parts.append("")
    for e in kept:
        parts.append(f"### `{e.path}`")
        parts.append("")
        parts.append(f"```{_lang(e.path)}")
        parts.append(e.text.rstrip("\n"))
        parts.append("```")
        parts.append("")
    return "\n".join(parts) + "\n"

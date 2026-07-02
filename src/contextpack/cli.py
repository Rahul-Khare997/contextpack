"""Command-line interface: walk → redact → count → budget → render."""
from __future__ import annotations

import argparse
import os
import sys
from typing import List

from . import __version__
from .budget import apply_budget
from .redact import redact
from .render import render
from .tokens import estimate_tokens, estimator_name
from .walker import walk


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="contextpack",
        description="Pack a codebase into a single LLM-ready context file "
        "(local-only, secret-redacting, token-budget aware).",
    )
    p.add_argument("path", help="directory (or file) to pack")
    p.add_argument("-o", "--output", help="write to this file instead of stdout")
    p.add_argument("--format", choices=["md", "xml", "plain"], default="md")
    p.add_argument("--max-tokens", type=int, default=None,
                   help="drop lowest-priority files to fit this budget")
    p.add_argument("--no-redact", action="store_true",
                   help="disable secret redaction (NOT recommended)")
    p.add_argument("--include", action="append", default=[], metavar="GLOB",
                   help="only include files matching GLOB (repeatable)")
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                   help="exclude files matching GLOB (repeatable)")
    p.add_argument("--no-gitignore", action="store_true",
                   help="do not honor .gitignore")
    p.add_argument("--version", action="version", version=f"contextpack {__version__}")
    return p


def run(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = os.path.abspath(args.path)
    if not os.path.exists(root):
        print(f"contextpack: path not found: {args.path}", file=sys.stderr)
        return 2

    entries = walk(
        root,
        includes=args.include,
        excludes=args.exclude,
        respect_gitignore=not args.no_gitignore,
    )
    if not entries:
        print("contextpack: no text files matched.", file=sys.stderr)
        return 1

    redactions = 0
    for e in entries:
        if not args.no_redact:
            r = redact(e.text)
            e.text = r.text
            e.redactions = r.count
            redactions += r.count
        e.tokens = estimate_tokens(e.text)

    kept, dropped = apply_budget(entries, args.max_tokens)
    total_tokens = sum(e.tokens for e in kept)
    dropped_tokens = sum(e.tokens for e in dropped)

    output = render(
        kept,
        args.format,
        root_name=os.path.basename(root.rstrip("/")) or root,
        total_tokens=total_tokens,
        redactions=redactions,
        dropped_paths=[e.path for e in dropped],
        dropped_tokens=dropped_tokens,
        estimator=estimator_name(),
    )

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(output)
        dest = args.output
    else:
        sys.stdout.write(output)
        dest = "stdout"

    print(
        f"contextpack: packed {len(kept)} files (~{total_tokens:,} tokens, "
        f"{estimator_name()}) → {dest} | redacted {redactions} secret(s) | "
        f"dropped {len(dropped)} file(s) to fit budget",
        file=sys.stderr,
    )
    return 0


def main() -> None:  # console_scripts entry point
    raise SystemExit(run())


if __name__ == "__main__":
    main()

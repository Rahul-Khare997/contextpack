# 📦 contextpack

**Pack an entire codebase into one LLM-ready file — without leaking your secrets.**

`contextpack` walks a repo, scrubs credentials, counts tokens, trims to a budget, and hands you a single clean document to paste into Claude/ChatGPT or feed to an agent. Runs 100% locally. **Zero required dependencies.**

![python](https://img.shields.io/badge/python-3.9%2B-blue)
![deps](https://img.shields.io/badge/dependencies-0-brightgreen)
![license](https://img.shields.io/badge/license-MIT-green)

```bash
pipx install contextpack        # or: pip install contextpack
contextpack ./my-project -o context.md --max-tokens 100000
```

```
contextpack: packed 42 files (~87,300 tokens, tiktoken/cl100k_base) → context.md
             | redacted 3 secret(s) | dropped 5 file(s) to fit budget
```

Done. `context.md` is ready to paste.

---

## Why another repo-packer?

Tools like this exist — `contextpack`'s bet is on the three things that actually bite you when you paste a repo into an LLM:

### 🔒 1. Secret redaction (on by default)
Before a single byte leaves your machine, `contextpack` scrubs API keys, tokens, private keys, and `SECRET=`-style assignments — replacing each with `«REDACTED:openai-key»` while keeping the surrounding code intact. You paste code, not credentials.

### 🎯 2. Token-budget awareness (no silent truncation)
Set `--max-tokens` and `contextpack` ranks files by how useful they are as context (READMEs and source first, tests and fixtures last), keeps what fits, and **tells you exactly what it dropped**. It never cuts a file in half and pretends it's whole.

### 🪶 3. Zero dependencies
Pure Python standard library. `tiktoken` is used for exact counts *only if it's already installed* — otherwise a fast `chars/4` heuristic. Nothing to break, installs anywhere.

---

## Usage

```bash
contextpack <path> [options]
```

| Option | Description |
|---|---|
| `-o, --output FILE` | Write to a file instead of stdout |
| `--format md\|xml\|plain` | Output format (default: `md`) |
| `--max-tokens N` | Drop lowest-priority files to fit a token budget |
| `--no-redact` | Disable secret redaction (not recommended) |
| `--include GLOB` | Only include files matching GLOB (repeatable) |
| `--exclude GLOB` | Exclude files matching GLOB (repeatable) |
| `--no-gitignore` | Ignore `.gitignore` |

### Examples

```bash
# Everything, redacted, as Markdown to stdout
contextpack .

# Only Python + docs, under a 50k-token budget, to a file
contextpack . --include "*.py" --include "*.md" --max-tokens 50000 -o ctx.md

# XML output for tools that prefer structured tags
contextpack ./service --format xml -o service.xml
```

### Ignoring files

`contextpack` honors your `.gitignore`, plus an optional `.contextpackignore`
(same glob/dir syntax) for things you want out of context but kept in git:

```gitignore
# .contextpackignore
docs/generated/
*.snap
fixtures/
```

Default-ignored already: `.git`, `node_modules`, `.venv`, `__pycache__`,
`dist`, `build`, lockfiles, images, and other binaries.

---

## What the output looks like

````markdown
# Packed context

> Repository: my-project
> Files packed: 42  |  Est. tokens: 87,300 (tiktoken/cl100k_base)  |  Secrets redacted: 3
> Dropped 5 file(s) (~12,400 tokens) to fit budget:
>   - tests/test_legacy.py
>   - ...

## File tree
```
├── README.md
└── src/
    └── app.py
```

## Files

### `src/app.py`
```python
API_KEY = "«REDACTED:assignment»"
...
```
````

---

## How it works

```
walk ──▶ redact ──▶ count tokens ──▶ budget (rank + trim) ──▶ render
```

Five small, independent modules ([`walker`](src/contextpack/walker.py),
[`redact`](src/contextpack/redact.py), [`tokens`](src/contextpack/tokens.py),
[`budget`](src/contextpack/budget.py), [`render`](src/contextpack/render.py)) —
each readable in one sitting.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT © 2026 Rahul Khare. Contributions welcome — see the issues.

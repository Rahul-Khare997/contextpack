"""Token estimation.

Uses ``tiktoken`` when it is importable, otherwise falls back to a fast and
dependency-free heuristic of ``ceil(len(text) / 4)`` — the widely used rule of
thumb of roughly four characters per token for English-like text.
"""

from __future__ import annotations

import math

# Attempt to load tiktoken lazily. It is entirely optional: contextpack ships
# with zero required dependencies, and every code path below works without it.
try:  # pragma: no cover - exercised implicitly depending on environment
    import tiktoken

    _ENCODER = tiktoken.get_encoding("cl100k_base")
except Exception:  # pragma: no cover - the common, dependency-free path
    tiktoken = None
    _ENCODER = None


def using_tiktoken() -> bool:
    """Return ``True`` if precise ``tiktoken`` counting is available."""
    return _ENCODER is not None


def estimate_tokens(text: str) -> int:
    """Estimate the number of tokens in ``text``.

    When ``tiktoken`` is installed the count is exact for the ``cl100k_base``
    encoding used by recent OpenAI and Anthropic-adjacent tokenizers. Otherwise
    a ``ceil(chars / 4)`` heuristic is used, which is a deliberate slight
    over-estimate so that budgets are respected conservatively.
    """
    if not text:
        return 0
    if _ENCODER is not None:
        return len(_ENCODER.encode(text))
    return math.ceil(len(text) / 4)


def estimator_name() -> str:
    """Return a short human-readable name for the active estimator."""
    return "tiktoken/cl100k_base" if using_tiktoken() else "heuristic (chars/4)"

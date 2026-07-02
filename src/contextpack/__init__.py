"""contextpack — pack an entire codebase into a single, LLM-ready context file.

contextpack walks a directory, redacts secrets, estimates tokens, trims to a
budget, and renders the result as Markdown, XML, or plain text — using only the
Python standard library.
"""

__version__ = "0.1.0"

from .redact import redact, RedactionResult  # noqa: E402,F401
from .tokens import estimate_tokens, estimator_name, using_tiktoken  # noqa: E402,F401

__all__ = [
    "__version__",
    "redact",
    "RedactionResult",
    "estimate_tokens",
    "estimator_name",
    "using_tiktoken",
]

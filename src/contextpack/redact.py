"""Secret detection and redaction.

Everything in contextpack runs locally, but the packed output is meant to be
pasted into a chat window or handed to an agent — so it is worth scrubbing
credentials before they ever leave the machine. This module holds a set of
conservative regular expressions for the most common secret shapes and replaces
each match with a ``«REDACTED:<type>»`` marker.

Redaction is intentionally biased toward removing a real secret at the cost of
the occasional false positive; a leaked key is far more expensive than a
redacted false alarm.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, List, Pattern

REDACTION_TEMPLATE = "«REDACTED:{kind}»"


@dataclass(frozen=True)
class SecretRule:
    """A single named secret pattern.

    ``pattern`` must contain a capture group named ``secret`` identifying the
    exact span to replace, so surrounding context (assignment keys, header
    names, quoting) is preserved in the output.
    """

    kind: str
    pattern: Pattern[str]


def _rule(kind: str, regex: str, flags: int = 0) -> SecretRule:
    return SecretRule(kind=kind, pattern=re.compile(regex, flags))


# Order matters: more specific / higher-confidence patterns first so that, for
# example, a private key block is labelled as such rather than caught by a
# broader assignment rule.
RULES: List[SecretRule] = [
    # PEM private key blocks (RSA/EC/OPENSSH/etc.). The whole body is replaced.
    _rule(
        "private-key",
        r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"
        r"(?P<secret>.*?)"
        r"-----END (?:[A-Z ]+ )?PRIVATE KEY-----",
        re.DOTALL,
    ),
    # AWS access key IDs.
    _rule("aws-access-key-id", r"(?P<secret>(?:AKIA|ASIA)[0-9A-Z]{16})"),
    # GitHub tokens (personal access, OAuth, server, refresh, fine-grained).
    _rule("github-token", r"(?P<secret>gh[pos_ru]_[A-Za-z0-9_]{20,255})"),
    # Slack tokens.
    _rule("slack-token", r"(?P<secret>xox[baprs]-[A-Za-z0-9-]{10,})"),
    # OpenAI-style secret keys (also covers project keys like sk-proj-...).
    _rule("openai-key", r"(?P<secret>sk-(?:proj-)?[A-Za-z0-9_-]{20,})"),
    # Google API keys.
    _rule("google-api-key", r"(?P<secret>AIza[0-9A-Za-z_-]{35})"),
    # Stripe keys.
    _rule("stripe-key", r"(?P<secret>(?:sk|rk)_(?:live|test)_[0-9A-Za-z]{16,})"),
    # JSON Web Tokens.
    _rule(
        "jwt",
        r"(?P<secret>eyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,})",
    ),
    # Authorization: Bearer <token>  /  Authorization: Basic <token>
    _rule(
        "authorization-header",
        r"(?i:authorization)\s*[:=]\s*(?i:bearer|basic|token)\s+(?P<secret>[A-Za-z0-9._~+/=-]{8,})",
    ),
    # Generic secret assignments: API_KEY=..., PASSWORD: "...", secret => '...'
    # Matches KEY, TOKEN, SECRET, PASSWORD, PASSWD, PWD, ACCESS_KEY, AUTH, etc.
    _rule(
        "assignment",
        r"(?i:[A-Z0-9_]*(?:API[_-]?KEY|SECRET|PASSWORD|PASSWD|PWD|ACCESS[_-]?KEY|"
        r"AUTH[_-]?TOKEN|PRIVATE[_-]?KEY|CLIENT[_-]?SECRET|TOKEN))"
        r"\s*(?::|=>|=|:=)\s*"
        r"['\"]?(?P<secret>[^\s'\"#;,]{4,})['\"]?",
    ),
]


@dataclass
class RedactionResult:
    """The outcome of redacting a single blob of text."""

    text: str
    count: int


def _redact_with_rule(text: str, rule: SecretRule) -> tuple[str, int]:
    hits = 0

    def _replace(match: "re.Match[str]") -> str:
        nonlocal hits
        secret = match.group("secret")
        if not secret:
            return match.group(0)
        hits += 1
        # Preserve the non-secret portion of the match, swap out only the value.
        start, end = match.span("secret")
        full = match.group(0)
        offset = match.start()
        return full[: start - offset] + REDACTION_TEMPLATE.format(kind=rule.kind) + full[end - offset:]

    new_text = rule.pattern.sub(_replace, text)
    return new_text, hits


def redact(text: str, rules: List[SecretRule] | None = None) -> RedactionResult:
    """Redact secrets in ``text`` and return the scrubbed text plus a count.

    Each detected secret value is replaced by ``«REDACTED:<type>»`` while the
    surrounding context (e.g. the ``API_KEY=`` prefix) is preserved.
    """
    active = RULES if rules is None else rules
    total = 0
    for rule in active:
        text, hits = _redact_with_rule(text, rule)
        total += hits
    return RedactionResult(text=text, count=total)

"""Shared fixtures and helpers for the openclaw-integration test suite.

This repo is integration + configuration + docs (no application source), so the
tests assert that the shipped artifacts are internally consistent and that the
security posture documented in the README actually holds in the config files:

  * openclaw.json (JSON5) parses and encodes the documented security policy,
  * docker-compose.yml is a well-formed, loopback-only Compose spec,
  * each skill's SKILL.md is wired to the service it claims, and
  * the docs do not drift from the config (model id, cron, endpoints, ...).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_json5(path: Path) -> dict:
    """Parse a JSON5 file (unquoted keys, // comments, trailing commas).

    Prefer the real `json5` package; if it is unavailable, fall back to a small
    normalizer that strips comments and trailing commas so the suite still runs
    on a bare interpreter. The normalizer is deliberately conservative: it skips
    `//` only when it is not inside a string literal.
    """
    text = path.read_text(encoding="utf-8")
    try:
        import json5  # type: ignore

        return json5.loads(text)
    except ImportError:
        return _loads_json5_fallback(text)


def _strip_line_comments(text: str) -> str:
    out_lines = []
    for line in text.splitlines():
        result = []
        in_str = False
        quote = ""
        escaped = False
        i = 0
        while i < len(line):
            ch = line[i]
            if in_str:
                result.append(ch)
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == quote:
                    in_str = False
                i += 1
                continue
            if ch in ('"', "'"):
                in_str = True
                quote = ch
                result.append(ch)
                i += 1
                continue
            if ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                break  # rest of the line is a comment
            result.append(ch)
            i += 1
        out_lines.append("".join(result))
    return "\n".join(out_lines)


def _loads_json5_fallback(text: str) -> dict:
    import json

    no_comments = _strip_line_comments(text)
    # Unquoted keys -> quoted keys: `  key:` becomes `  "key":`.
    quoted_keys = re.sub(
        r'([\{\[,]\s*)([A-Za-z_][A-Za-z0-9_]*)(\s*):',
        r'\1"\2"\3:',
        no_comments,
    )
    # Drop trailing commas before } or ].
    no_trailing = re.sub(r",(\s*[}\]])", r"\1", quoted_keys)
    return json.loads(no_trailing)


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def openclaw_config() -> dict:
    return load_json5(REPO_ROOT / "openclaw.json")


@pytest.fixture(scope="session")
def compose_spec() -> dict:
    import yaml

    return yaml.safe_load((REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8"))


def read_text(*parts: str) -> str:
    return REPO_ROOT.joinpath(*parts).read_text(encoding="utf-8")

"""Cross-document consistency tests.

These guard against doc drift: the README and INTEGRATION guide must agree with
the actual config (model id, cron schedule, ports) and the repo must not ship
unresolved spec placeholders or real secrets.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

DOC_FILES = ["README.md", "INTEGRATION.md", "OpenClaw_INTEGRATION.md"]


def _read(name: str) -> str:
    return (REPO_ROOT / name).read_text(encoding="utf-8")


def test_required_files_present():
    for name in ["README.md", "INTEGRATION.md", "LICENSE", ".gitignore", ".env.example",
                 "openclaw.json", "docker-compose.yml"]:
        assert (REPO_ROOT / name).is_file(), f"missing {name}"


def test_license_is_mit_with_correct_holder():
    license_text = _read("LICENSE")
    assert "MIT License" in license_text
    assert "Copyright (c) 2026 Antoni Romera Luis" in license_text


def test_readme_model_matches_config(openclaw_config):
    model = openclaw_config["agent"]["model"]
    assert model in _read("README.md")
    assert model in _read("INTEGRATION.md")


def test_readme_cron_schedule_matches_config(openclaw_config):
    schedule = openclaw_config["cron"][0]["schedule"]
    assert schedule in _read("INTEGRATION.md")


def test_docs_state_loopback_gateway_port(compose_spec):
    # The Gateway port in the docs must match the one published in compose.
    mapping = compose_spec["services"]["openclaw"]["ports"][0]  # "127.0.0.1:18789:18789"
    host_port = mapping.split(":")[1]
    for name in ("README.md", "INTEGRATION.md"):
        text = _read(name)
        assert host_port in text
        assert "127.0.0.1" in text


def test_no_unresolved_spec_placeholders():
    # The finalized README/INTEGRATION must not carry authoring markers.
    pattern = re.compile(r"\[(TODO|confirm|FIXME)\]", re.IGNORECASE)
    for name in ["README.md", "INTEGRATION.md"]:
        hits = pattern.findall(_read(name))
        assert not hits, f"{name} still has unresolved markers: {hits}"


def test_env_example_lists_documented_vars():
    env = _read(".env.example")
    for var in ("TELEGRAM_BOT_TOKEN", "SLACK_BOT_TOKEN", "SLACK_APP_TOKEN"):
        assert var in env, f".env.example must list {var}"


def test_env_example_has_no_real_values():
    # Every KEY=VALUE assignment must have an empty value (placeholders only).
    for line in _read(".env.example").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        assert value == "", f"{key} must not ship a real value in .env.example"


def test_no_real_telegram_or_slack_tokens_committed():
    # Crude secret scan across tracked text artifacts.
    bot_token = re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{30,}\b")   # Telegram bot token
    slack_token = re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")  # Slack token
    for name in DOC_FILES + [".env.example", "openclaw.json", "docker-compose.yml"]:
        path = REPO_ROOT / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        assert not bot_token.search(text), f"possible Telegram token in {name}"
        assert not slack_token.search(text), f"possible Slack token in {name}"

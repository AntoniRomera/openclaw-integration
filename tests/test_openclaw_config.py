"""Tests for openclaw.json — the single source of truth for the integration.

These assert the documented security posture is actually encoded in config, so a
careless edit that weakens it fails CI rather than shipping silently.
"""

from __future__ import annotations

import re

CRON_FIELD_RE = re.compile(r"^\S+\s+\S+\s+\S+\s+\S+\s+\S+$")


def test_config_parses(openclaw_config):
    assert isinstance(openclaw_config, dict)
    assert openclaw_config, "openclaw.json parsed to an empty document"


def test_default_model_is_local_ollama(openclaw_config):
    # README/INTEGRATION standardize on the local, private model for tool-use reliability.
    assert openclaw_config["agent"]["model"] == "ollama/llama3.1"


def test_non_main_sessions_are_docker_sandboxed(openclaw_config):
    sandbox = openclaw_config["agents"]["defaults"]["sandbox"]
    assert sandbox["mode"] == "non-main", "all non-main sessions must be sandboxed"
    assert sandbox["backend"] == "docker", "sandbox must use throwaway Docker containers"


def test_dangerous_tools_denied_in_sandbox(openclaw_config):
    deny = openclaw_config["tools"]["sandbox"]["deny"]
    # A prompt-injection in an untrusted DM must not be able to escalate to these.
    for tool in ("browser", "cron", "gateway", "docker"):
        assert tool in deny, f"sandbox must deny the '{tool}' tool"


def test_telegram_requires_pairing(openclaw_config):
    tg = openclaw_config["channels"]["telegram"]
    assert tg["dmPolicy"] == "pairing", "unknown senders must be gated behind pairing"


def test_telegram_allowlist_has_single_owner_placeholder(openclaw_config):
    allow_from = openclaw_config["channels"]["telegram"]["allowFrom"]
    assert isinstance(allow_from, list)
    assert len(allow_from) == 1, "allowFrom must contain ONLY the owner's id"
    # Must ship a placeholder, never a real numeric id committed to the repo.
    only = allow_from[0]
    assert not only.strip().isdigit(), "a real Telegram id must not be committed"
    assert "<" in only and ">" in only, "expected a <placeholder> for the owner id"


def test_erp_is_native_mcp_and_read_only(openclaw_config):
    erp = openclaw_config["mcp"]["servers"]["erp"]
    assert erp["transport"] == "http"
    assert erp["url"].startswith("http://mcp-erp:8069")
    assert erp["readOnly"] is True, "demo ERP must be read-only"


def test_erp_allows_only_read_tools(openclaw_config):
    allow = openclaw_config["mcp"]["servers"]["erp"]["allowTools"]
    assert set(allow) == {"list_invoices", "get_partner", "search_products"}
    # Defense in depth: no obviously mutating verb in the allowlist.
    for name in allow:
        assert not re.search(r"create|update|delete|write|post|pay|confirm", name), name


def test_cron_jobs_well_formed(openclaw_config):
    cron = openclaw_config["cron"]
    assert isinstance(cron, list) and cron, "expected at least one cron job"
    for job in cron:
        for field in ("name", "schedule", "skill", "deliver", "session"):
            assert field in job, f"cron job missing required field '{field}'"
        # 5-field crontab expression.
        assert CRON_FIELD_RE.match(job["schedule"]), f"bad cron expr: {job['schedule']!r}"


def test_shipped_heartbeat_runs_job_hunt_on_weekday_mornings(openclaw_config):
    job = next(j for j in openclaw_config["cron"] if j["name"] == "weekday-job-hunt")
    assert job["schedule"] == "0 8 * * 1-5"
    assert job["skill"] == "job-hunt"
    assert job["deliver"] == "telegram"
    assert job["session"] == "main"

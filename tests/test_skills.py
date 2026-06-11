"""Tests for the OpenClaw workspace skills (workspace/skills/<name>/SKILL.md).

Each skill must have valid YAML front-matter, a name matching its folder, and
must reference the clawnet service it wraps. This keeps the skills internally
consistent and aligned with TOOLS.md / openclaw.json.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

SKILLS_DIR = Path(__file__).resolve().parent.parent / "workspace" / "skills"

EXPECTED_SKILLS = {"job-hunt", "erp-query", "agent-run"}

# Each skill must mention the clawnet hostname of the service it wraps.
SKILL_SERVICE_HOST = {
    "job-hunt": "job-aggregator:8000",
    "erp-query": "mcp-erp:8069",
    "agent-run": "agents:9000",
}


def _skill_dirs():
    return sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())


def _split_front_matter(text: str):
    assert text.startswith("---"), "SKILL.md must start with YAML front-matter"
    parts = text.split("---", 2)
    assert len(parts) >= 3, "malformed front-matter delimiters"
    return yaml.safe_load(parts[1]), parts[2]


def test_expected_skills_exist():
    found = {p.name for p in _skill_dirs()}
    assert found == EXPECTED_SKILLS


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_skill_has_skill_md(skill_dir):
    assert (skill_dir / "SKILL.md").is_file(), f"{skill_dir.name} missing SKILL.md"


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_front_matter_name_matches_folder(skill_dir):
    meta, _ = _split_front_matter((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    assert meta["name"] == skill_dir.name
    assert meta.get("description", "").strip(), "skill needs a non-empty description"


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_skill_references_its_service(skill_dir):
    body = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    host = SKILL_SERVICE_HOST[skill_dir.name]
    assert host in body, f"{skill_dir.name} must reference {host}"


def test_erp_skill_is_read_only_in_spirit():
    body = (SKILLS_DIR / "erp-query" / "SKILL.md").read_text(encoding="utf-8").lower()
    assert "read-only" in body
    assert "readonly=true" in body


def test_skills_match_agents_md_table():
    agents_md = (SKILLS_DIR.parent / "AGENTS.md").read_text(encoding="utf-8")
    for skill in EXPECTED_SKILLS:
        assert skill in agents_md, f"AGENTS.md must document the '{skill}' skill"

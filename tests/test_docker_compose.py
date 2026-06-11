"""Structural tests for docker-compose.yml.

The deep validation (full Compose-spec resolution) lives in
scripts/compose-config-check.sh and runs in CI. These pure-Python tests assert
the structural invariants that matter for security and for keeping the file in
sync with the rest of the integration, without requiring Docker to be installed.
"""

from __future__ import annotations

EXPECTED_SERVICES = {"openclaw", "ollama", "job-aggregator", "mcp-erp", "agents"}


def test_compose_parses(compose_spec):
    assert isinstance(compose_spec, dict)
    assert "services" in compose_spec


def test_no_obsolete_version_key(compose_spec):
    # Modern Compose ignores top-level `version:`; it should not be present.
    assert "version" not in compose_spec


def test_expected_services_present(compose_spec):
    assert set(compose_spec["services"]) == EXPECTED_SERVICES


def test_gateway_bound_to_loopback_only(compose_spec):
    ports = compose_spec["services"]["openclaw"].get("ports", [])
    assert ports, "openclaw must publish the Gateway port"
    for mapping in ports:
        # Compose short syntax string: "127.0.0.1:18789:18789".
        assert mapping.startswith("127.0.0.1:"), f"Gateway must be loopback-only: {mapping}"
        assert "0.0.0.0" not in mapping


def test_only_the_gateway_publishes_a_host_port(compose_spec):
    # Every other service must stay internal (expose only), never published.
    for name, svc in compose_spec["services"].items():
        if name == "openclaw":
            continue
        assert "ports" not in svc, f"{name} must not publish host ports (use expose)"


def test_single_private_network(compose_spec):
    networks = compose_spec.get("networks", {})
    assert "clawnet" in networks
    for name, svc in compose_spec["services"].items():
        assert svc.get("networks") == ["clawnet"], f"{name} must be on clawnet"


def test_mcp_erp_runs_demo_and_readonly(compose_spec):
    erp = compose_spec["services"]["mcp-erp"]
    assert "--demo" in erp["command"], "ERP must run in demo mode"
    assert "READONLY=true" in erp["environment"], "ERP must be read-only"


def test_openclaw_depends_on_healthy_backends(compose_spec):
    deps = compose_spec["services"]["openclaw"]["depends_on"]
    assert set(deps) == {"ollama", "job-aggregator", "mcp-erp", "agents"}
    for name, cond in deps.items():
        assert cond["condition"] == "service_healthy", name


def test_every_service_has_a_healthcheck(compose_spec):
    for name, svc in compose_spec["services"].items():
        assert "healthcheck" in svc, f"{name} is missing a healthcheck"


def test_sibling_repos_are_built_from_relative_paths(compose_spec):
    expected = {
        "job-aggregator": "../ai-job-aggregator",
        "mcp-erp": "../mcp-erp-server",
        "agents": "../ai-agents-framework",
    }
    for svc, context in expected.items():
        assert compose_spec["services"][svc]["build"] == context

# Integrating the AI repos with OpenClaw (external management)

Wire the AI portfolio repos into **OpenClaw** so the whole stack can be driven and scheduled
from a phone (Telegram / Slack) — securely, over **Tailscale**, with nothing exposed to the
public internet. This is the canonical integration guide.

## Architecture

```mermaid
flowchart LR
    Phone["📱 Telegram / Slack (Antoni)"] -- Tailscale VPN --> GW[OpenClaw Gateway :18789 localhost]
    subgraph Host["Server — private Docker net 'clawnet'"]
      GW --> RT[Agent Runtime]
      RT -->|skill: job-hunt| JA[AI Job Aggregator :8000]
      RT -->|native MCP: erp-query| ERP[MCP ERP server :8069 · demo data]
      RT -->|skill: agent-run| AG[AI Agents Framework :9000]
      RT -->|model| OL[(Ollama :11434)]
      CRON[cron / heartbeat] --> RT
    end
```

Each repo is reached through a **skill** (`workspace/skills/<name>/SKILL.md`) — or, for the
ERP, a **native MCP server** — that the agent calls over the private network. OpenClaw is the
control plane; the repos do the work.

## Portfolio repo map (all 6 accounted for)

| Repo | Role | Integration | Where |
|------|------|-------------|-------|
| `self-hosted-ai` (Ollama) | model provider | OpenClaw **model** | `openclaw.json` → `agent.model: "ollama/llama3.1"` |
| `ai-job-aggregator` | jobs HTTP API | Skill **job-hunt** | `workspace/skills/job-hunt/` |
| `mcp-erp-server` | demo ERP (read-only) | **native MCP** (skill fallback) | `openclaw.json` → `mcp.servers.erp`, `workspace/skills/erp-query/` |
| `ai-agents-framework` | task runner | Skill **agent-run** | `workspace/skills/agent-run/` |
| `openclaw-integration` | this repo | control plane / config | — |
| `terraform-aws-modules` | deployment infra (IaC) | **out of the live data path** | not in `docker-compose.yml` |

> `terraform-aws-modules` provisions infrastructure; it is not a runtime service, so it is
> intentionally excluded from `docker-compose.yml` and the agent's skills.

## Install

OpenClaw can run as a host daemon **or** as a pinned container — pick one.

```bash
# Option A — host daemon (recommended for the Gateway)
npm install -g openclaw@latest        # Node 24, or 22.19+ LTS
openclaw onboard --install-daemon
openclaw gateway status

# Option B — container (pinned). `latest` is a documented fallback only.
#   docker compose up -d openclaw      # uses ghcr.io/openclaw/openclaw:0.9 (see docker-compose.yml)

# Drop this scaffold into place
cp openclaw.json ~/.openclaw/openclaw.json
cp -r workspace/* ~/.openclaw/workspace/

# Bring up the repos + Ollama on the private clawnet network
docker compose up -d --build
openclaw doctor                       # surfaces risky/misconfigured policies — run before exposure
```

Then pull a model and pair your messaging account:

```bash
docker exec -it ollama ollama pull llama3.1   # standardized model for tool-use reliability

# message the bot once on Telegram, then approve the pairing code it shows:
openclaw pairing approve telegram <code>
```

Set your Telegram numeric id in `openclaw.json` (`channels.telegram.allowFrom`) — get it from
@userinfobot. Put channel tokens in `.env` (see `.env.example`); never commit real secrets.

## Driving it externally

From Telegram, once paired:

- *"find remote python/odoo jobs over 55k"* → **job-hunt**
- *"how many invoices last week in the demo ERP?"* → **erp-query** (read-only)
- *"research X and summarise"* → **agent-run**

### Scheduled (heartbeat)

The cron schedule is defined in **`openclaw.json` → `cron:`** (the single source of truth).
The shipped job:

```json5
// openclaw.json
cron: [
  {
    name: "weekday-job-hunt",
    schedule: "0 8 * * 1-5",     // every weekday 08:00 (server local time)
    skill: "job-hunt",
    args: { q: "python odoo backend", remote: true, min_salary: 55000, limit: 10 },
    deliver: "telegram",
    session: "main",
  },
]
```

> The exact key names (`name`/`schedule`/`skill`/`args`/`deliver`/`session`) should be
> re-validated against your installed OpenClaw version's automation docs
> (`docs.openclaw.ai/automation/cron-jobs`).

## Security (read before any remote access)

OpenClaw can run shell, files, browser and Docker — treat inbound DMs as **untrusted input**.

- **Never** bind the Gateway to `0.0.0.0` / a public port. Keep it on `127.0.0.1:18789`.
- Expose remotely **only via Tailscale** (`docs.openclaw.ai/gateway/tailscale`). Reuse the
  tailnet already used by `self-hosted-ai`.
- Keep `dmPolicy: "pairing"` and an `allowFrom` allowlist with **only the owner's id**.
- Sandbox non-main sessions: `agents.defaults.sandbox.mode: "non-main"`, `backend: "docker"`.
- Deny dangerous tools in sandboxed sessions: `tools.sandbox.deny: ["browser","cron","gateway","docker"]`.
- Keep `erp-query` read-only (`READONLY=true`, `mcp.servers.erp.readOnly: true`) and `agent-run`
  budgeted (`max_steps` / `max_tokens`).
- Before exposing anything, read the Gateway exposure runbook and run `openclaw doctor`.

## Reference

- Docs home: `docs.openclaw.ai` · Config: `/gateway/configuration` · Skills: `/tools/skills`
- Remote/Tailscale: `/gateway/remote`, `/gateway/tailscale` · Security: `/gateway/security`
- MCP: `/tools/mcp` · Automation: `/automation/cron-jobs`
- Skill registry: ClawHub (`clawhub.ai`) — if you later publish a skill publicly.

# Tool conventions

Skills live in `skills/<name>/SKILL.md` and call local services over the private `clawnet`
Docker network. Nothing here is published to the public internet — remote access to the
Gateway is via Tailscale only.

## Service / endpoint reference

| Service              | Endpoint (clawnet)            | Protocol            | Notes                                  |
|----------------------|-------------------------------|---------------------|----------------------------------------|
| AI Job Aggregator    | `http://job-aggregator:8000`  | HTTP (FastAPI)      | `GET /search` — job-hunt skill         |
| MCP ERP server       | `http://mcp-erp:8069`         | MCP / JSON-RPC 2.0  | demo data, READONLY=true — erp-query   |
| AI Agents Framework  | `http://agents:9000`          | HTTP (FastAPI)      | `POST /run` — agent-run skill          |
| Ollama (LLM)         | `http://ollama:11434`         | HTTP               | model provider (`ollama/llama3.1`)     |
| OpenClaw Gateway     | `127.0.0.1:18789`             | HTTP (loopback)     | control plane; NOT on clawnet          |
| Tailscale            | tailnet (reused from self-hosted-ai) | WireGuard    | the ONLY remote path to the Gateway    |

## Conventions

- **clawnet-only resolution.** All service hostnames above resolve only inside the `clawnet`
  Docker network. The agent must not try to reach hosts outside clawnet (no public internet,
  no other tailnet nodes from inside a skill).
- **Loopback Gateway.** The Gateway binds `127.0.0.1:18789` only. It is reached remotely
  exclusively through Tailscale — never bind `0.0.0.0` or a public port.
- **Native MCP for ERP.** The ERP is wired as a native MCP server in `openclaw.json`
  (`mcp.servers.erp`); the erp-query SKILL.md HTTP examples are a fallback.

## Budget conventions (per skill)

| Skill      | Budget knobs                                  | Default            |
|------------|-----------------------------------------------|--------------------|
| job-hunt   | `limit` (results)                             | 10                 |
| erp-query  | `limit` (rows per tool)                        | 20                 |
| agent-run  | `max_steps`, `max_tokens`                       | 12 steps / 40k tok |

Always set step/token budgets on `agent-run` to prevent runaway loops and uncontrolled spend.

## Cron / heartbeat

Scheduled work is defined in `openclaw.json` under the `cron:` array (the source of truth — see
`INTEGRATION.md`). The shipped job runs **job-hunt** every weekday at 08:00 and DMs the matches
to the owner via Telegram.

## Sandbox tool-policy

Non-main (sandboxed) sessions run in a throwaway Docker container and have the dangerous tools
denied in `openclaw.json` (`tools.sandbox.deny`):

- **Denied in sandbox:** `browser`, `cron`, `gateway`, `docker`.
- **Available in sandbox:** `shell`, `files` — confined to the sandbox container's filesystem.

Re-enable a denied tool only per-session and only when you genuinely need it.

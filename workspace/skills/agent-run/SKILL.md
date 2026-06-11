---
name: agent-run
description: Delegate a multi-step task to the AI Agents Framework (multi-model orchestration with skills + persistent memory). Use for research or automation that needs more than a single tool call.
---

# Agent run

Wraps the **AI Agents Framework** (`http://agents:9000`), a FastAPI/asyncio task runner with
multi-model routing (Gemini / Claude / Ollama) and persistent memory. Reachable only inside
the `clawnet` Docker network.

## Contract

```
POST http://agents:9000/run
Content-Type: application/json
```

### Request body

| Field        | Type   | Default | Notes                                                            |
|--------------|--------|---------|-----------------------------------------------------------------|
| `task`       | string | —       | Required. Natural-language task to plan and execute.            |
| `max_steps`  | int    | `12`    | Hard cap on planner/executor iterations.                        |
| `max_tokens` | int    | `40000` | Total token budget across the run.                              |
| `model`      | string | server  | Optional override, e.g. `ollama/llama3.1` or a flagship id.     |

Always pass `max_steps` and `max_tokens` — they cap runaway loops and spend.

### Response body

```json
{
  "status": "ok",
  "result": "…final answer / summary…",
  "steps_used": 7,
  "tokens_used": 18234,
  "error": null
}
```

`status` is `ok`, `budget_exceeded`, or `error`. On non-`ok`, `error` carries a message
and `result` may be a partial answer.

## How to run

```bash
curl -s -X POST http://agents:9000/run \
  -H 'content-type: application/json' \
  -d "$(jq -n \
        --arg task "$TASK" \
        --argjson steps "${MAX_STEPS:-12}" \
        --argjson tokens "${MAX_TOKENS:-40000}" \
        '{task:$task, max_steps:$steps, max_tokens:$tokens}')" \
| jq '{status, result, steps_used, tokens_used, error}'
```

> Synchronous by default: `/run` blocks until the task finishes or a budget is hit. For long
> jobs prefer the cron/heartbeat path (see `INTEGRATION.md`) so the result is DM'd when ready,
> rather than holding a chat reply open.

## Output to the user

- `status: ok` → summarise `result` concisely; mention `steps_used`/`tokens_used` only if asked.
- `status: budget_exceeded` → say it hit the budget, share the partial `result`, and offer to
  re-run with a higher `max_steps`/`max_tokens` (ask for confirmation — it costs tokens).
- `status: error` → report `error` plainly. Do not retry automatically.

## Budget & safety

- This skill can spend money if `model` (or the server default) routes to a paid flagship.
  Treat any explicit budget increase or paid-model override as a **spend action** and confirm
  first per `AGENTS.md`.
- The framework holds persistent memory; do not pass secrets or `.env` contents in `task`.

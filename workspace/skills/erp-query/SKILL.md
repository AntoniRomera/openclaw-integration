---
name: erp-query
description: Read-only lookups against the demo ERP (invoices, partners, products) via the MCP ERP server. Use for quick data questions. Never write, modify, or delete.
---

# ERP query (read-only)

Wraps the generic **MCP ERP server** (`http://mcp-erp:8069`). **Demo data only** — this is the
clean-room build (`--demo`, `READONLY=true`), it contains no real client data. Reachable only
inside the `clawnet` Docker network.

## Recommended wiring: native MCP (not this skill)

The preferred integration is to let OpenClaw speak MCP directly, so the three tools below
appear as first-class, typed tools. This is already configured in `openclaw.json`:

```json5
mcp: {
  servers: {
    erp: {
      transport: "http",
      url: "http://mcp-erp:8069/",
      allowTools: ["list_invoices", "get_partner", "search_products"],
      readOnly: true,
    },
  },
}
```

Use this skill's HTTP examples only as a fallback when native MCP is unavailable.

## Tools (exact names — mirror mcp-erp-server)

### `list_invoices`
- **Params:** `partner_id?` (int), `date_from?` (`YYYY-MM-DD`), `date_to?` (`YYYY-MM-DD`),
  `limit?` (int, default 20).
- **Returns:** `[{ id, number, partner_id, partner_name, date, amount_total, currency, state }]`.

### `get_partner`
- **Params:** `partner_id?` (int) OR `name?` (string) — supply at least one.
- **Returns:** `{ id, name, email, phone, country, is_company }`.

### `search_products`
- **Params:** `query` (string), `limit?` (int, default 20).
- **Returns:** `[{ id, name, default_code, list_price, currency, qty_available }]`.

## How to call (JSON-RPC 2.0 over HTTP — fallback)

MCP tool invocations use the `tools/call` method:

```bash
curl -s -X POST http://mcp-erp:8069/ \
  -H 'content-type: application/json' \
  -d "$(jq -n --arg q "$QUERY" '{
        jsonrpc: "2.0",
        id: 1,
        method: "tools/call",
        params: { name: "search_products", arguments: { query: $q, limit: 20 } }
      }')" \
| jq '.result'
```

Swap `name` / `arguments` for `list_invoices` or `get_partner` as needed.

## Output to the user

Summarise concisely: for invoices give count + total; for partners give the matched record;
for products give name · code · price · stock. Note that all figures are **demo data**.

## Rules

- **Read-only, always.** Refuse any request to create, update, delete, post, confirm, pay, or
  otherwise mutate ERP records — the server is `READONLY=true` and so are you.
- If asked for something not covered by the three tools above, say so rather than guessing.
- Never imply the demo figures are real client data.

## Error handling

- JSON-RPC `error` object → report the `message`; do not retry mutating calls.
- Connection failure → "ERP server unavailable"; do not fabricate records.

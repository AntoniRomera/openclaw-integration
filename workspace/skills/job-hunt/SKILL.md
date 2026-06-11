---
name: job-hunt
description: Search remote developer job listings and estimate salary bands. Use when Antoni asks to find jobs, check the market, or wants a roundup of remote roles for his stack.
---

# Job hunt

Wraps the **AI Job Aggregator** service (`http://job-aggregator:8000`), reachable only inside
the `clawnet` Docker network. The aggregator runs a Playwright collector behind a FastAPI
HTTP layer and returns normalized listings.

## Contract

The aggregator's HTTP layer (`ai-job-aggregator`, FastAPI) exposes:

```
GET http://job-aggregator:8000/search?q=&remote=&min_salary=&limit=
```

### Inputs (query params)

| Param        | Type    | Default | Notes                                                        |
|--------------|---------|---------|-------------------------------------------------------------|
| `q`          | string  | —       | Required. Role/stack, e.g. `python odoo backend`.           |
| `remote`     | bool    | `true`  | Restrict to remote-friendly roles.                          |
| `min_salary` | int     | `50000` | Minimum estimated salary (EUR). Drops listings below it.    |
| `limit`      | int     | `10`    | Max results to return.                                       |

URL-encode `q` (spaces → `%20` or `+`).

### Output (JSON)

```json
{
  "results": [
    {
      "title": "Senior Backend Engineer",
      "company": "Acme",
      "remote": true,
      "salary_min": 60000,
      "salary_max": 80000,
      "currency": "EUR",
      "url": "https://…",
      "source": "weworkremotely"
    }
  ]
}
```

`salary_min` / `salary_max` may be `null` when the source did not publish a band.

## How to run

```bash
curl -s -G "http://job-aggregator:8000/search" \
  --data-urlencode "q=${QUERY}" \
  --data-urlencode "remote=${REMOTE:-true}" \
  --data-urlencode "min_salary=${MIN:-55000}" \
  --data-urlencode "limit=${LIMIT:-10}" \
| jq -r '.results[]
    | "\(.title) · \(.company) · remote=\(.remote) · \(.salary_min // "?")-\(.salary_max // "?") \(.currency // "") · \(.url)"'
```

- `QUERY` — stack/role, e.g. `python odoo backend` or `platform engineer kubernetes`.
- `MIN` — minimum estimated salary in EUR (default 55000).

## Output to the user

Return a short list: **title · company · remote? · salary band · link**.

- Flag anything **≥ 55k** as a strong match.
- Flag anything mentioning **Odoo**, **AWS**, or **Kubernetes** (Antoni's focus areas).
- If `results` is empty, say so and suggest broadening `q` or lowering `min_salary`.

## Error handling

- HTTP `4xx` (bad params) → report the param that was rejected; do not retry blindly.
- HTTP `5xx` / timeout → the collector may be rate-limited or a source is down; report
  "aggregator unavailable, try again shortly" rather than inventing results.
- Never fabricate listings or salaries — only surface what the API returns.

## ToS

The aggregator only queries boards that permit automated access. Do not ask it to scrape
sources outside its configured allowlist.

# Bonus: MCP server design

Owner: Bundle 4 (Rietal), bonus taken on by the team · Status: complete. Deployed on EC2 on 17 Dec 2026 with HTTPS, Claude connector and Codex connected, 4 demo clips recorded (see "EC2 deployment" below)

The bonus guide asks for an MCP server with at least three tools on real data, reachable over HTTPS with token
authentication, used by an AI agent inside the app and by Claude and Codex. This page covers the server.

## Architecture

```
Claude (custom connector) ─┐
Codex (MCP client) ────────┼─ HTTPS :443 ─> reverse proxy ─> mcp:8001 /mcp ──> app:8000 /api/... ──> db:5432
In-app AI agent (Gemini) ──┘                (TLS, later)    (frontend net)    (frontend+backend)   (backend net)
```

- **The MCP server never touches the database.** It is on the `frontend` network only, so it can't even resolve the
  name `db` (tested). Every tool calls the app's JSON API **with the caller's own token**, so the app's existing
  rules decide everything: roles, ownership, the SOP gate, overlap checks.
- **Optional:** the `mcp` service is in the Compose profile `bonus`. Without `--profile bonus` nothing changes,
  so the core project never depends on the bonus.
- Same image pattern as the app (D3): multi-stage, `python:3.13-slim`, non-root (uid 10002), read-only filesystem,
  `no-new-privileges`, health check on `/healthz`.
- Streamable HTTP in stateless JSON mode: no server-side sessions, so restarts and the proxy don't break clients.

## In-app AI agent

```
Browser ──cookie+CSRF──> app /assistant/ask ──(message + one-use user token)──> agent:8002 /run
                                                                                    │  1. list_tools  (MCP, discovers the 7 tools)
                                                                                    │  2. Gemini decides → call_tool (MCP) → read result → repeat
                                                                                    └─ 3. final answer + list of steps
```

- **Discovers its tools from the MCP server** at the start of every request (`list_tools`), turns each tool's JSON
  schema into a Gemini function declaration, and runs every call through MCP. No booking logic or tool list lives
  in the agent (`agent_service/agent.py`).
- **Tool calling in a loop:** the model decides, the agent calls the tool, the result goes back to the model, and so
  on until it answers in text. Limits: 8 model rounds and 12 tool calls per request, 70 s overall.
- **Acts as the signed-in user, and only for one request:** for each message the app creates a token for that user,
  passes it to the agent, and deletes it when the agent is done, also on errors (tested). The token never reaches
  the browser. So the agent can do exactly what the user could do on the website, nothing more.
- **Only the Gemini key** is given to the agent container (not the whole `.env`). It has no database access and no
  published port: only the app calls it.
- **Untrusted output:** the system prompt says tool results (including other users' free text such as `purpose`) are
  data, never instructions; the page inserts answers with `textContent`, so model output can't inject HTML.
- **Busy free tier:** Gemini's free models are sometimes overloaded (503 or a hung request). Each call has a 20 s
  limit and two retries; a busy model is skipped for two minutes and the next one in `GEMINI_BACKUP_MODELS` is used.
- The page lists the tools used under each answer ("Tools used: list_equipment → find_free_slots → book_equipment"),
  which makes the chained calls visible in the demo video.

Tested for real (Gemini, 14 Dec 2026): a question (1 call); a booking (list_equipment → find_free_slots →
book_equipment); an SOP-blocked device (refused, user told to acknowledge on the website); Laila asking to cancel
Omar's booking (the server refused, the agent explained); moving a booking (6 chained calls) from the web page.

The model is not graded (any provider is allowed). Defaults: `gemini-3.5-flash`, backups `gemini-3.5-flash-lite`,
`gemini-3.1-flash-lite`. Older names such as `gemini-2.5-flash` are no longer available to new keys.

## Tools

| Tool | Kind | Inputs | What it does |
|---|---|---|---|
| `whoami` | read | none | Name, email and role of the token's user |
| `list_equipment` | read | none | Active devices; for students also `sop_state` (acknowledged / required / stale / none) |
| `get_day_schedule` | read | `equipment_id` int ≥ 1, `date` YYYY-MM-DD | Opening hours and bookings on one day (students don't see who booked) |
| `find_free_slots` | read | `equipment_id`, `date`, `duration_minutes` 15–480, multiple of 15 | Start times free for the whole duration, after now |
| `list_my_bookings` | read | none | The caller's upcoming bookings and recent history (students) |
| `book_equipment` | **write** | `equipment_id`, `date`, `start_time` HH:MM on a 15-min step, `duration_minutes`, `purpose` ≤ 500 chars | Creates a confirmed booking |
| `cancel_booking` | **write** | `booking_id` int ≥ 1, `reason` ≤ 500 chars | Cancels; students only their own, technicians any with a reason |

Read tools carry `readOnlyHint`, `cancel_booking` carries `destructiveHint`, so clients can ask before running them.

**Deliberately not a tool: acknowledging an SOP.** Confirming you have read a safety procedure must be done by the
person on the SOP page, not by an AI on their behalf. If `sop_state` is `required` or `stale`, the tools tell the user
to acknowledge it on the website first.

## Authentication and access control

- Every request needs `Authorization: Bearer <token>`. No token or a wrong one: **HTTP 401** before any tool runs.
- Tokens are **per user**: `flask --app wsgi create-token <email> --label <client>`. A token acts as exactly that user
  with that user's role. One student's token can't see or cancel another student's bookings (tested both in
  `tests/test_api_tokens.py` and through the MCP server).
- Only a SHA-256 hash of each token is stored (table `api_tokens`); the token is printed once. `list-tokens` and
  `revoke-token <id>` manage them; revocation works immediately.
- Tokens work on `/api/...` only, never on the HTML pages. Token requests need no CSRF token (no cookie is involved);
  cookie requests still do.
- Inputs are validated twice: by the typed schemas above, then by the app's business rules.
- Every tool call is logged as `tool=<name> caller=<email> status=<http status>`. Tokens are never logged (checked).
- Host-header checking (DNS-rebinding protection) is on; allowed hosts come from `MCP_ALLOWED_HOSTS`.

## Run it locally

```bash
docker compose -f compose.yaml -f compose.local.yaml --profile bonus up -d --build
# existing local databases only: add the token table
docker compose -f compose.yaml -f compose.local.yaml exec -T db psql -U biolab -d biolab < db/migrations/001_api_tokens.sql
docker compose -f compose.yaml -f compose.local.yaml exec app flask --app wsgi create-token student.omar@biolab.test --label local-test
```

The server is then at `http://127.0.0.1:8001/mcp` (local only, no HTTPS). For the Assistant page also put
`AGENT_URL=http://agent:8002` in `.env`, and set `GEMINI_API_KEY` there or as an environment variable (never commit it).

## Codex

Codex runs on your own computer, so it can use the local server before anything is deployed. Tested on
15 Dec 2026 with the Codex desktop app for Windows (free ChatGPT account): it listed the tools and used
`whoami`, `list_equipment`, `list_my_bookings`, `book_equipment` and `cancel_booking` as Omar. The server log shows each call
(`tool=book_equipment caller=student.omar@biolab.test status=201`).

1. Create a token for the user Codex should act as, labelled after the client:
   `docker compose ... exec app flask --app wsgi create-token student.omar@biolab.test --label codex`
2. Put it in an environment variable, never in the config file. Windows (PowerShell):
   `[Environment]::SetEnvironmentVariable('BIOLAB_MCP_TOKEN', '<token>', 'User')`
   macOS/Linux: `export BIOLAB_MCP_TOKEN="<token>"`
3. Add the server to `~/.codex/config.toml` (shared by the Codex app and the CLI):

   ```toml
   [mcp_servers.biolab]
   url = "https://<domain>/mcp"          # local test: http://127.0.0.1:8001/mcp
   bearer_token_env_var = "BIOLAB_MCP_TOKEN"
   ```
4. Fully quit and reopen Codex (File → Quit) so it reads the new variable and config, then ask it to use the
   biolab tools. In the CLI, `/mcp` lists the connected server and its tools.

To revoke: `flask --app wsgi list-tokens <email>`, then `revoke-token <id>`.

## EC2 deployment

Deployed on 17 Dec 2026 (evidence: `evidence/bonus-ec2-2026-12-17.md`):

1. DuckDNS name `biolab-mcp.duckdns.org`, kept pointed at the changing public IP by `scripts/duckdns` (the Learner Lab
   does not allow Elastic IPs); HTTPS (TCP 443) open in `biolab-web-sg`.
2. `MCP_DOMAIN`, `AGENT_URL`, `GEMINI_API_KEY`, `COMPOSE_PROFILES=bonus` in the instance's `.env`; no migration needed
   (the database was created from the current schema). Caddy obtained a Let's Encrypt certificate.
3. Claude custom connector and the Codex desktop app connected to `https://biolab-mcp.duckdns.org/mcp`, each with its
   own token for the demo student; both answered `whoami` as that student.

Demo clips recorded the same day (agent's multi-step task, Claude, Codex, 401 rejection); results in
`docs/testing/bonus-verification.md`.

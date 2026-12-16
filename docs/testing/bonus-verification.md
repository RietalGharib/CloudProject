# Bonus Verification & Demo Shot-List (AI Agent & MCP)

Owner: Bundle 6 — Testing & Documentation (Ammar Mahmoud, 23102389)  
Reference: `CSE363_Bonus_AI_Agent_MCP_Guide` & `docs/bonus/mcp-design.md`

## Automated & repository checks (verified in CI)

| Requirement | Where verified | Status |
|---|---|---|
| MCP server exposes ≥3 typed read + write tools, no direct DB access | `tests/test_bonus_contracts.py`, `mcp_server/server.py` | Verified in CI |
| Per-user bearer token auth, 401 on missing/invalid/revoked tokens, cross-user isolation | `tests/test_api_tokens.py` (16 tests) | Verified in CI |
| In-app AI agent discovers tools via `mcp.list_tools()` and loops with bounds | `tests/test_assistant.py` (10 tests), `tests/test_bonus_contracts.py` | Verified in CI |
| Bonus services optional (`profiles: ["bonus"]`) and isolated from `backend` DB network | `tests/test_bonus_contracts.py`, `.github/workflows/ci.yml` | Verified in CI |
| All 3 containers (`app`, `mcp`, `agent`) build cleanly and run as non-root | `.github/workflows/ci.yml` (`docker-build` job) | Verified in CI |
| Architecture diagram, README (Claude + Codex snippet), `.env.example` | `docs/bonus/architecture.svg`, `README.md`, `.env.example` | Verified in CI |

## Live EC2 & demo video checklist (4 required clips)

Before recording: hide all bearer tokens, `GEMINI_API_KEY`, and AWS Account ID.

1. **In-app AI agent multi-step task:** Open `http://<public-ip>/assistant/` as a student, ask it to find a free slot and book a device, and show the visible tool chain (`list_equipment → find_free_slots → book_equipment`) plus the confirmed booking on My bookings.
2. **Claude custom connector:** In Claude, connect to `https://<MCP_DOMAIN>/mcp` with `Authorization: Bearer <token>` and run a multi-step query/booking showing tool calls.
3. **Codex MCP client:** Run `/mcp` in Codex to show the 7 tools listed from `https://<MCP_DOMAIN>/mcp`, then invoke a read + write tool and show the MCP container log (`tool=... caller=... status=...`).
4. **Unauthorized request rejected (401):** Run `curl -i -X POST https://<MCP_DOMAIN>/mcp` (missing token) and with a wrong token, showing HTTP `401 Unauthorized` before any tool executes.

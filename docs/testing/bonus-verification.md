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

### Results: recorded on EC2, 17 Dec 2026

All four clips were recorded against `https://biolab-mcp.duckdns.org/mcp` (EC2, Let's Encrypt certificate) as the
demo student Youssef Adel. Details: `evidence/bonus-ec2-2026-12-17.md`. The video files are kept outside the
repository; in clip 3 the AWS Session ID line (an account e-mail) is blurred.

| Clip | What it shows | Result |
|---|---|---|
| 1. Assistant | Gemini agent finds the next open day (`list_equipment → find_free_slots → get_day_schedule`), then books the PCR thermocycler (`… → book_equipment`, booking #8); My bookings shows it | Pass |
| 2. Claude connector | Connector details (URL, read vs write tools); `whoami`, `list_equipment`, `find_free_slots`, `book_equipment` (booking #9) | Pass |
| 3. Codex | Codex MCP settings list `biolab` with 7 tools; centrifuge booking refused by the SOP gate; PCR booking made; server log `tool=book_equipment caller=student.youssef@biolab.test status=201` | Pass |
| 4. 401 | `curl -i -X POST` without a token and with a fake token: both `HTTP/1.1 401 Unauthorized`, `invalid_token` | Pass |


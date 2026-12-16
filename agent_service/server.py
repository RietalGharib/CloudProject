"""HTTP wrapper around the agent, called by the portal's Assistant page.

POST /run   {"message": "...", "history": [{"role": "user"|"assistant", "text": "..."}], "token": "blp_..."}
         -> {"answer": "...", "steps": [...], "tools_discovered": [...]}
GET  /healthz

The port is never published: only containers on the Compose network reach it.
It holds the Gemini key; the token in each request is a short-lived token for
the signed-in user, created and revoked by the app around the request.
"""
import asyncio
import logging
import os
from dataclasses import asdict

import uvicorn
from google.genai import errors as genai_errors
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from agent import GeminiModel, ModelBusy, run_task

MCP_URL = os.environ.get("BIOLAB_MCP_URL", "http://mcp:8001/mcp")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
# Tried in order when the main model is busy (free-tier 503s), comma-separated.
GEMINI_BACKUP_MODELS = tuple(m.strip() for m in os.environ.get("GEMINI_BACKUP_MODELS", "gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",") if m.strip())
LAB_TIMEZONE = os.environ.get("APP_TIMEZONE", "Africa/Cairo")
RUN_TIMEOUT = 70.0      # the portal gives up after 75 s
PORT = int(os.environ.get("AGENT_PORT", "8002"))

log = logging.getLogger("biolab.agent")
model = GeminiModel(GEMINI_API_KEY, GEMINI_MODEL, GEMINI_BACKUP_MODELS) if GEMINI_API_KEY else None


def _first(exc, kind):
    """The first exception of a kind, also inside ExceptionGroups (the MCP client wraps errors in them)."""
    if isinstance(exc, kind):
        return exc
    for inner in getattr(exc, "exceptions", ()):
        found = _first(inner, kind)
        if found is not None:
            return found
    return None


def error(message, status):
    return JSONResponse({"error": message}, status_code=status)


async def run(request: Request):
    if model is None:
        return error("The assistant is not configured (GEMINI_API_KEY is not set).", 503)
    try:
        body = await request.json()
    except ValueError:
        return error("Send JSON.", 400)
    message, history, token = body.get("message"), body.get("history") or [], body.get("token")
    if not isinstance(message, str) or not 1 <= len(message.strip()) <= 1000:
        return error("message must be 1-1000 characters.", 400)
    if not isinstance(token, str) or not token.startswith("blp_"):
        return error("A user token is required.", 401)
    if not isinstance(history, list) or len(history) > 10:
        return error("history must be a list of at most 10 turns.", 400)
    try:
        result = await asyncio.wait_for(
            run_task(message=message.strip(), history=history, token=token, mcp_url=MCP_URL,
                     model=model, lab_timezone=LAB_TIMEZONE),
            RUN_TIMEOUT)
    except TimeoutError:
        return error("The request took too long. Try a simpler request.", 504)
    except Exception as exc:     # noqa: BLE001 - every failure becomes a clear message for the user
        if _first(exc, ModelBusy) is not None:
            return error("The AI service is busy right now. Try again in a minute.", 503)
        client_error = _first(exc, genai_errors.ClientError)
        if client_error is not None:
            log.warning("Gemini refused the request: %s %s", client_error.code, client_error.status)
            if client_error.code == 429:
                return error("The AI service's free quota is used up for now. Try again in a minute.", 503)
            return error("The AI service rejected the request. Check GEMINI_API_KEY and GEMINI_MODEL.", 502)
        if _first(exc, genai_errors.APIError) is not None:
            log.warning("Gemini server error")
            return error("The AI service is not responding. Try again shortly.", 502)
        log.exception("agent run failed")      # MCP server down, network errors, ...
        return error("The assistant could not reach the booking tools. Try again shortly.", 502)
    return JSONResponse({"answer": result.answer, "steps": [asdict(s) for s in result.steps],
                         "tools_discovered": result.tools_discovered})


async def healthz(_request: Request):
    return JSONResponse({"status": "ok", "model_configured": model is not None})


app = Starlette(routes=[Route("/run", run, methods=["POST"]), Route("/healthz", healthz, methods=["GET"])])

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s", force=True)
    uvicorn.run(app, host="0.0.0.0", port=PORT)

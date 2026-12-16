"""Bonus: the in-app AI assistant page.

The browser sends a message here (session cookie + CSRF header, like any other
form). For each message the app creates a token for the signed-in user, sends
the message and that token to the agent service, and deletes the token when the
agent has finished. So the agent works through the MCP server with exactly the
user's rights, and no token outlives the request or ever reaches the browser.
"""
import json
import logging
import urllib.error
import urllib.request

from flask import Blueprint, abort, current_app, g, jsonify, render_template, request

from app import api_tokens, db
from app.auth import login_required

bp = Blueprint("assistant", __name__, url_prefix="/assistant")
log = logging.getLogger(__name__)

AGENT_TIMEOUT_SECONDS = 75
MAX_MESSAGE = 1000
MAX_HISTORY = 10


def _agent_url():
    url = current_app.config.get("AGENT_URL")
    if not url:
        abort(404)
    return url


@bp.get("/")
@login_required
def page():
    _agent_url()
    return render_template("assistant.html")


@bp.post("/ask")
@login_required
def ask():
    url = _agent_url()
    body = request.get_json(silent=True) or {}
    message, history = body.get("message"), body.get("history") or []
    if not isinstance(message, str) or not 1 <= len(message.strip()) <= MAX_MESSAGE:
        return jsonify(error=f"Write a message of 1-{MAX_MESSAGE} characters."), 400
    if not isinstance(history, list):
        return jsonify(error="Bad history."), 400
    history = [{"role": "assistant" if t.get("role") == "assistant" else "user", "text": str(t.get("text", ""))[:MAX_MESSAGE]}
               for t in history[-MAX_HISTORY:] if isinstance(t, dict)]

    with db.transaction() as conn:
        token_id, token = api_tokens.create_token(conn, user_id=g.user["id"], label="assistant (single request)")
    try:
        payload = json.dumps({"message": message.strip(), "history": history, "token": token}).encode()
        req = urllib.request.Request(f"{url}/run", data=payload, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=AGENT_TIMEOUT_SECONDS) as resp:
                result = json.load(resp)
        except urllib.error.HTTPError as exc:
            try:
                detail = json.load(exc).get("error")
            except ValueError:
                detail = None
            return jsonify(error=detail or "The assistant failed. Try again."), 502
        except (urllib.error.URLError, TimeoutError, ValueError):
            log.warning("assistant: agent service unreachable or too slow")
            return jsonify(error="The assistant is not available right now. Try again in a moment."), 503
    finally:
        with db.transaction() as conn:
            api_tokens.delete_token(conn, token_id)

    steps = [{"tool": s.get("tool"), "ok": bool(s.get("ok"))} for s in result.get("steps", [])]
    log.info("assistant: user=%s steps=%s", g.user["email"], ",".join(s["tool"] for s in steps) or "-")
    return jsonify(answer=str(result.get("answer", "")), steps=steps)

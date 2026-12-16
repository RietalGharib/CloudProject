"""Personal API tokens (bonus: MCP server and AI agent, Bundle 4).

A token lets a program act as one user on the JSON API (/api/...), sent as
`Authorization: Bearer <token>`. The MCP server forwards each caller's token
to the app, so the app's own role and ownership checks decide what that
caller may see and change: one user's token can never reach another user's
bookings.

Security choices:
  * Tokens are 256-bit random values; only their SHA-256 hash is stored. A
    plain fast hash is enough here because the token has full entropy (unlike
    a password, it can't be guessed from a dictionary).
  * A token is shown exactly once, when created (flask --app wsgi create-token).
  * Revoked tokens stop working immediately; nothing is cached.
  * Tokens work on /api/ only, never on the HTML pages, and requests that use
    one don't need the CSRF token: no browser cookie is involved.
"""
import hashlib
import secrets

PREFIX = "blp_"          # makes a leaked token easy to recognise (and to search for)


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_token(conn, *, user_id, label):
    """Create a token for a user. Returns (token_id, token); store the token, it is not shown again."""
    label = (label or "").strip()
    if not 1 <= len(label) <= 100:
        raise ValueError("The label must be 1-100 characters, e.g. 'claude-connector'.")
    token = PREFIX + secrets.token_urlsafe(32)
    row = conn.execute(
        "INSERT INTO api_tokens (user_id, token_hash, label) VALUES (%s, %s, %s) RETURNING id",
        (user_id, hash_token(token), label),
    ).fetchone()
    return row["id"], token


def user_for_token(conn, token):
    """The user a valid, unrevoked token belongs to (id, email, full_name, role), or None."""
    if not token or not token.startswith(PREFIX) or len(token) > 200:
        return None
    return conn.execute(
        """
        UPDATE api_tokens t SET last_used_at = now()
        FROM users u
        WHERE t.token_hash = %s AND t.revoked_at IS NULL AND u.id = t.user_id
        RETURNING u.id, u.email, u.full_name, u.role::text AS role
        """,
        (hash_token(token),),
    ).fetchone()


def tokens_for_user(conn, user_id):
    return conn.execute(
        """
        SELECT id, label, created_at, last_used_at, revoked_at
        FROM api_tokens WHERE user_id = %s ORDER BY created_at
        """,
        (user_id,),
    ).fetchall()


def revoke_token(conn, token_id):
    """Revoke one token by id. Returns False if there is no active token with that id."""
    row = conn.execute(
        "UPDATE api_tokens SET revoked_at = now() WHERE id = %s AND revoked_at IS NULL RETURNING id",
        (token_id,),
    ).fetchone()
    return row is not None


def delete_token(conn, token_id):
    """Remove a token row completely (used for the assistant's one-request tokens)."""
    conn.execute("DELETE FROM api_tokens WHERE id = %s", (token_id,))

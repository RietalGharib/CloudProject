"""Account management commands (task 2.7). There is no self-registration:
the team issues every (synthetic) account with these commands.

On EC2, inside the running app container:
    docker compose exec app flask --app wsgi create-user student.omar@biolab.test --name "Omar Fathy" --role student
    docker compose exec app flask --app wsgi set-password student.omar@biolab.test
    docker compose exec app flask --app wsgi list-users
Passwords are prompted for (hidden, typed twice) and never echoed or logged.
For scripts, BIOLAB_PASSWORD can supply the password instead of the prompt.

API tokens for the MCP server (bonus), one per user and client:
    docker compose exec app flask --app wsgi create-token student.omar@biolab.test --label claude-connector
    docker compose exec app flask --app wsgi list-tokens student.omar@biolab.test
    docker compose exec app flask --app wsgi revoke-token 3
A token is printed once and never stored in readable form.
"""
import functools

import click
from flask import current_app
from psycopg import errors
from werkzeug.security import generate_password_hash

from app import api_tokens, db

MIN_PASSWORD_LENGTH = 8


def _validate_password(_ctx, _param, value):
    if len(value) < MIN_PASSWORD_LENGTH:
        raise click.BadParameter(f"use at least {MIN_PASSWORD_LENGTH} characters")
    return value


password_option = click.option(
    "--password", prompt=True, hide_input=True, confirmation_prompt=True,
    envvar="BIOLAB_PASSWORD", callback=_validate_password,
    help="Prompted for if omitted (recommended: a password on the command line ends up in shell history).",
)


def closes_pool(command):
    """Close the connection pool when a one-off command finishes.

    The web app keeps its pool for the life of the gunicorn worker, but a CLI
    run that leaves it open makes Python wait ~5 s per pool thread at exit.
    Test runs keep the pool: the same app object serves more requests afterwards.
    """
    @functools.wraps(command)
    def wrapped(*args, **kwargs):
        try:
            return command(*args, **kwargs)
        finally:
            if not current_app.testing:
                current_app.extensions["db_pool"].close()

    return wrapped


def init_app(app):
    @app.cli.command("create-user")
    @click.argument("email")
    @click.option("--name", "full_name", required=True, help='Full name, e.g. "Omar Fathy".')
    @click.option("--role", type=click.Choice(["student", "technician"]), required=True)
    @password_option
    @closes_pool
    def create_user(email, full_name, role, password):
        """Create a student or technician account."""
        email = email.strip().lower()
        try:
            with db.transaction() as conn:
                row = conn.execute(
                    """
                    INSERT INTO users (email, full_name, role, password_hash)
                    VALUES (%s, %s, %s, %s) RETURNING id
                    """,
                    (email, full_name.strip(), role, generate_password_hash(password)),
                ).fetchone()
        except errors.UniqueViolation:
            raise click.ClickException(f"{email} already exists; use set-password to change its password.") from None
        current_app.logger.info("Created %s account %s (id %s)", role, email, row["id"])
        click.echo(f"Created {role} {email} (id {row['id']}).")

    @app.cli.command("set-password")
    @click.argument("email")
    @password_option
    @closes_pool
    def set_password(email, password):
        """Set a new password for an existing account."""
        email = email.strip().lower()
        with db.transaction() as conn:
            updated = conn.execute(
                "UPDATE users SET password_hash = %s WHERE email = %s",
                (generate_password_hash(password), email),
            ).rowcount
        if not updated:
            raise click.ClickException(f"No account with email {email}.")
        click.echo(f"Password updated for {email}.")

    @app.cli.command("list-users")
    @closes_pool
    def list_users():
        """List accounts (never shows password hashes)."""
        with db.transaction() as conn:
            rows = conn.execute(
                "SELECT id, role::text AS role, email, full_name FROM users ORDER BY role, email"
            ).fetchall()
        for r in rows:
            click.echo(f"{r['id']:>4}  {r['role']:<10}  {r['email']:<32}  {r['full_name']}")
        click.echo(f"{len(rows)} account(s).")

    @app.cli.command("create-token")
    @click.argument("email")
    @click.option("--label", required=True, help='What the token is for, e.g. "claude-connector" or "codex".')
    @closes_pool
    def create_token(email, label):
        """Create an API token that acts as this user (printed once)."""
        email = email.strip().lower()
        with db.transaction() as conn:
            user = conn.execute("SELECT id, role::text AS role FROM users WHERE email = %s", (email,)).fetchone()
            if user is None:
                raise click.ClickException(f"No account with email {email}.")
            try:
                token_id, token = api_tokens.create_token(conn, user_id=user["id"], label=label)
            except ValueError as error:
                raise click.ClickException(str(error)) from None
        current_app.logger.info("Created API token %s (%s) for %s", token_id, label.strip(), email)
        click.echo(f"Token {token_id} for {email} ({user['role']}), label {label.strip()!r}:")
        click.echo(token)
        click.echo("Store it now (password manager or the client's secret setting): it is not shown again.")

    @app.cli.command("list-tokens")
    @click.argument("email")
    @closes_pool
    def list_tokens(email):
        """List a user's API tokens (ids and labels only; tokens are never shown again)."""
        email = email.strip().lower()
        with db.transaction() as conn:
            user = conn.execute("SELECT id FROM users WHERE email = %s", (email,)).fetchone()
            if user is None:
                raise click.ClickException(f"No account with email {email}.")
            rows = api_tokens.tokens_for_user(conn, user["id"])
        for r in rows:
            state = f"revoked {r['revoked_at']:%Y-%m-%d}" if r["revoked_at"] else "active"
            used = f"{r['last_used_at']:%Y-%m-%d %H:%M}" if r["last_used_at"] else "never"
            click.echo(f"{r['id']:>4}  {r['label']:<24}  {state:<20}  last used {used}")
        click.echo(f"{len(rows)} token(s).")

    @app.cli.command("revoke-token")
    @click.argument("token_id", type=int)
    @closes_pool
    def revoke_token(token_id):
        """Revoke an API token by id (see list-tokens). Takes effect immediately."""
        with db.transaction() as conn:
            if not api_tokens.revoke_token(conn, token_id):
                raise click.ClickException(f"No active token with id {token_id}.")
        current_app.logger.info("Revoked API token %s", token_id)
        click.echo(f"Token {token_id} revoked.")

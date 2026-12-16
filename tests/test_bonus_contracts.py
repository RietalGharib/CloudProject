"""Contract, security, and architecture checks for the AI Agent & MCP bonus (Bundle 6)."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _service_block(compose_text: str, service: str) -> str:
    marker = f"  {service}:\n"
    assert marker in compose_text, f"Service '{service}' missing from compose.yaml"
    after = compose_text.split(marker, 1)[1]
    lines = []
    for line in after.splitlines():
        if line and not line.startswith("    ") and not line.startswith("#"):
            break
        lines.append(line)
    return "\n".join(lines)


def test_bonus_services_are_optional_and_isolated_from_database_network():
    compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    for service in ("mcp", "agent", "proxy"):
        block = _service_block(compose, service)
        assert 'profiles: ["bonus"]' in block, f"{service} must stay behind the bonus profile"
        assert "- backend" not in block, f"{service} must not attach to the backend DB network"
    proxy = _service_block(compose, "proxy")
    assert '"443:443"' in proxy


def test_mcp_server_exposes_typed_read_and_write_tools_without_db_access():
    source = (ROOT / "mcp_server" / "server.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    assert "psycopg" not in imports, "MCP server must call the app API, never PostgreSQL directly"

    tools = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr == "tool":
                    tools.append(node.name)
                    assert ast.get_docstring(node), f"MCP tool '{node.name}' must have a clear description"

    expected_read = {"whoami", "list_equipment", "get_day_schedule", "find_free_slots", "list_my_bookings"}
    expected_write = {"book_equipment", "cancel_booking"}
    assert expected_read.issubset(set(tools))
    assert expected_write.issubset(set(tools))
    assert len(tools) >= 3
    assert "acknowledge_sop" not in tools, "SOP acknowledgement must remain a human action on the website"
    assert "AppTokenVerifier" in source
    assert 'streamable_http_path="/mcp"' in source


def test_agent_discovers_tools_from_mcp_and_bounds_loop():
    source = (ROOT / "agent_service" / "agent.py").read_text(encoding="utf-8")
    assert "await mcp.list_tools()" in source
    assert "await mcp.call_tool(" in source
    assert "MAX_STEPS" in source
    assert "MAX_CALLS" in source
    assert "psycopg" not in source


def test_bonus_env_example_and_deliverables_present():
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for key in ("MCP_DOMAIN", "AGENT_URL", "GEMINI_API_KEY", "COMPOSE_PROFILES"):
        assert key in env_example, f"{key} missing from .env.example"

    assert (ROOT / "docs" / "bonus" / "architecture.svg").is_file()
    assert (ROOT / "docs" / "bonus" / "mcp-design.md").is_file()
    assert (ROOT / "mcp_server" / "Caddyfile").is_file()

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "[mcp_servers.biolab]" in readme
    assert "bearer_token_env_var" in readme
    assert "Claude (custom connector)" in readme


def test_api_tokens_migration_is_idempotent(conn):
    sql = (ROOT / "db" / "migrations" / "001_api_tokens.sql").read_text(encoding="utf-8")
    conn.execute(sql)
    conn.execute(sql)
    conn.commit()

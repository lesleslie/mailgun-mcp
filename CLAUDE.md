# CLAUDE.md

Start with [AGENTS.md](AGENTS.md) for contributor instructions and the
[README](README.md) for installation, startup, and the current tool inventory.

## Runtime and tool registration

- `mailgun_mcp/main.py` contains the FastMCP server, the standalone `http_app`
  factory, and the `register_<group>_tools()` functions. Mailgun HTTP calls use
  `httpx2.AsyncClient` with HTTPX2 Basic authentication; response JSON parsing is
  synchronous after the request completes.
- `mailgun_mcp/__main__.py` provides the Oneiric CLI. Both CLI startup and the
  standalone FastMCP HTTP lifespan call `apply_mailgun_tool_profile()`.
- `mailgun_mcp/tools/profiles.py` defines the registration map. Visibility is
  selected server-wide via `MAILGUN_TOOL_PROFILE`. The minimal, standard, and
  full profiles expose 1, 19, and 34 tools respectively, including
  `discover_tools`. Full is the default. See the
  [profile rationale](docs/architecture/tool-profile-rationale.md).

Use `uv run python -m mailgun_mcp start` for the managed server. For a standalone
local development server, use:

```bash
uv run python -m uvicorn mailgun_mcp.main:http_app --factory --host 127.0.0.1 --port 3039 --reload
```

The tool handlers read `MAILGUN_API_KEY` from the process environment.
`send_message` additionally needs the exact active `MAILGUN_DOMAIN`. Other tools
that need a domain take it explicitly. The MCP listener does not authenticate
clients; keep it local and only connect trusted clients.

## Verification

```bash
uv run pytest
uv run pytest tests/test_mailgun_runtime.py tests/unit/test_tool_profile.py
uv run crackerjack run -v
```

`tests/test_mailgun_runtime.py` exercises a real MCP client and HTTPX2 mock
transport, including authenticated requests and an upstream 401.
`tests/unit/test_tool_profile.py` checks the named tools and profile counts.
Registration tests opt out of the legacy test-only `.run()` wrapper with
`pytest.mark.no_tool_wrapper`. A liveness response is not evidence of working
Mailgun credentials, delivery to a recipient, or even correct tool registration;
check the relevant path separately. Don't use real Mailgun credentials for tests.

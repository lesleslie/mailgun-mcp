# Mailgun MCP Server — Qwen Code context

Use [AGENTS.md](AGENTS.md) for contributor instructions and the
[README](README.md) for setup and the current tool surface. This is a FastMCP 4
server using Python 3.14+, Oneiric and HTTPX2, not a FastAPI proxy.

```bash
uv sync
uv run python -m mailgun_mcp start
uv run pytest
uv run crackerjack run -v
```

The server uses the process environment for `MAILGUN_API_KEY`, for the exact
`MAILGUN_DOMAIN` when sending, and for `MAILGUN_TOOL_PROFILE`. Keep the MCP
listener local and never commit credentials. Verify registration via MCP
discovery and use the mock transport tests for changes to HTTP requests; a
healthy listener alone does not verify Mailgun credentials or delivery.

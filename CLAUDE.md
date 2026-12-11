# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

For a shorter, tool-neutral bootstrap document, start with `AGENTS.md`.

## Project Overview

This is a comprehensive Mailgun MCP (Model Context Protocol) server built with FastMCP. It exposes 33 MCP tools covering the full Mailgun API, including email sending, domain management, event tracking, statistics, suppression lists, routes, templates, and webhooks.

## Project Structure

- `mailgun_mcp/main.py` - Main MCP server with 33 tools exposed via `register_<group>_tools()` functions
- `mailgun_mcp/tools/profiles.py` - Tool profile dispatch surface (`PROFILE_REGISTRATIONS`, `_build_registration_map`, `register_all_tool_groups`)
- `mailgun_mcp/__main__.py` - Oneiric CLI entry point; calls `apply_mailgun_tool_profile` from `startup()`
- `tests/unit/test_tool_profile.py` - Tool profile wiring tests (16 tests)
- `tests/unit/test_tool_profile.py::test_full_registers_all_33_tools` - Inline parity assertion for FULL profile
- `docs/architecture/tool-profile-rationale.md` - 3-tier profile rationale
- `pyproject.toml` - UV-based dependency management

## Tool Profile System

mailgun-mcp uses the shared `_apply_tool_profile()` helper from `mcp-common`
(>=0.18.0) to gate tool visibility per client.

- **Env var:** `MAILGUN_TOOL_PROFILE` (values: `minimal` / `standard` / `full`; default `full`)
- **Tier mapping** (full table in `docs/architecture/tool-profile-rationale.md`):
  - `MINIMAL`: 0 mailgun tools (only `discover_tools` meta-tool)
  - `STANDARD`: 18 daily-driver tools (send, stats, events, domain, routes, templates)
  - `FULL`: 33 tools (all groups, including suppression + webhook management)
- **Wiring:** `mailgun_mcp.main.apply_mailgun_tool_profile(server)` — async helper invoked from `MailgunMCPServer.startup()` in `__main__.py`.
- **Discovery:** `discover_tools` is auto-registered by the W0 helper at every tier.

## Development Commands

### Environment Setup

```bash
# Install dependencies (uses uv)
uv sync

# Set required environment variables
export MAILGUN_API_KEY="your-api-key"
export MAILGUN_DOMAIN="your-domain"  # Required only for message sending
```

### Running the MCP Server

```bash
# Run via the Oneiric CLI (recommended; binds http://127.0.0.1:3039)
python -m mailgun_mcp

# Development server with auto-reload (uvicorn --factory)
uvicorn mailgun_mcp.main:http_app --factory --reload

# Production server (uvicorn --factory, drop --reload)
uvicorn mailgun_mcp.main:http_app --factory
```

### Testing

```bash
# Run all tests
python -m pytest

# Run specific test
python -m pytest tests/test_main.py::test_send_message_requires_credentials

# Run with verbose output and coverage
python -m pytest -v --cov=mailgun_mcp
```

### Development Tools

```bash
# Format code
uv run ruff format

# Lint code
uv run ruff check
```

## Architecture

### MCP Tool Pattern

All tools in `mailgun_mcp/main.py` follow a consistent pattern:

1. **Credential Check**: Validate `MAILGUN_API_KEY` (and `MAILGUN_DOMAIN` for domain-specific operations)
1. **Request Building**: Construct params/data dict with required and optional fields
1. **API Call**: Use httpx AsyncClient to make authenticated requests to Mailgun
1. **Response Handling**: Return JSON on success or structured error dict on failure

```mermaid
sequenceDiagram
    participant Client as MCP Client
    participant Tool as MCP Tool
    participant Validator as Credential Validator
    participant API as Mailgun API

    Client->>Tool: Invoke tool
    Tool->>Validator: Check MAILGUN_API_KEY
    alt No API key
        Validator-->>Tool: Missing
        Tool-->>Client: configuration_error
    else API key exists
        Validator->>Tool: Build request params
        Tool->>API: HTTP POST/GET with auth
        alt API Error (4xx/5xx)
            API-->>Tool: Error response
            Tool-->>Client: mailgun_error
        else Success
            API-->>Tool: JSON response
            Tool-->>Client: Success data
        end
    end
```

### Error Response Format

All tools return errors in this format:

```python
{
    "error": {
        "type": "configuration_error" | "mailgun_error",
        "message": "Description of the error",
        "details": "Optional additional details",
    }
}
```

### Tool Categories

Tools are organized by Mailgun API functionality:

- **Email Management** (`send_tools` group): `send_message` with support for attachments, tags, scheduling
- **Domain Management** (`domain_tools` group): Create, list, get, delete, verify domains

**Domain Lifecycle**

```mermaid
stateDiagram-v2
    [*] --> Creating: create_domain()
    Creating --> PendingVerification: Domain created
    PendingVerification --> Verifying: verify_domain()
    Verifying --> Active: DNS verified
    Verifying --> Failed: DNS check failed
    Active --> Updating: update_domain()
    Updating --> Active: Changes saved
    Active --> Deleting: delete_domain()
    Deleting --> [*]
    Failed --> Retrying: verify_domain()
    Retrying --> PendingVerification

    note right of Active
        Fully operational
        Can send emails
    end note

    note right of Failed
        Check DNS records
        Verify MX records
    end note
```

- **Event Tracking** (`events_tools` group): Query email events (opens, clicks, deliveries)
- **Statistics** (`stats_tools` group): Get email metrics and analytics
- **Suppression Lists** (`suppression_tools` group): Manage bounces, complaints, unsubscribes
- **Route Management** (`routes_tools` group): Create and manage routing rules
- **Template Management** (`templates_tools` group): CRUD operations for email templates
- **Webhook Management** (`webhook_tools` group): Configure event webhooks, verify webhook signatures, notify webhook events

## Environment Variables

- `MAILGUN_API_KEY` - Your Mailgun API key (required for all operations)
- `MAILGUN_DOMAIN` - Your Mailgun domain (required only for `send_message` tool)

Most tools require only the API key. The domain is validated separately for message sending operations.

## Testing Strategy

### Mock Pattern

Tests use unittest.mock and monkeypatch to:

- Mock environment variables via `monkeypatch.setattr("mailgun_mcp.main.get_mailgun_api_key", lambda: "test-key")`
- Mock httpx.AsyncClient with `patch('mailgun_mcp.main.httpx.AsyncClient')` to avoid real API calls
- Capture request data to verify correct payload formatting

### Coverage

The test suite covers:

- Configuration errors (missing credentials)
- Successful API responses for all tool categories
- Mailgun API error handling (4xx/5xx responses)
- Optional parameter handling (e.g., CC/BCC for emails)

### Running Individual Tests

Each tool has dedicated tests. Use specific test names to run individual tests:

```bash
python -m pytest tests/test_main.py::test_send_message_with_optional_fields
python -m pytest tests/test_main.py::test_create_domain_with_mock_response
```

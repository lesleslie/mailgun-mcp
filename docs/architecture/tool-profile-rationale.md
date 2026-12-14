# Tool profile rationale — mailgun-mcp

**Status:** Adopted 2026-08-18 (W2b.1, task 7)
**Owner:** mailgun-mcp maintainers

The server originally registered 31 Mailgun API tools at import time. It now
selects a server-wide profile at startup through the shared
`mcp_common.tools.dispatch._apply_tool_profile` helper. Every profile includes
`discover_tools`, which reports the tools exposed by the running server.

## Tier mapping

| Profile | Groups | Mailgun tools | Total with discovery |
| --- | --- | ---: | ---: |
| `minimal` | None | 0 | 1 |
| `standard` | Send, stats, events, domains, routes, templates | 18 | 19 |
| `full` | Standard plus suppression and webhooks | 33 | 34 |

Full adds nine suppression tools and six webhook tools: four for managing
Mailgun webhooks and two local helpers for signature verification and event
notification. Standard keeps the common workflow available without exposing
suppression and webhook management. Minimal is useful for transport and
registration smoke tests.

## Startup and verification

Set `MAILGUN_TOOL_PROFILE` to `minimal`, `standard`, or `full` before starting
the server. The default is `full`. The CLI startup hook and the standalone
`http_app` lifespan both call `apply_mailgun_tool_profile()`. A process restart
is required to change profiles. There is no per-client selection or YAML
override; a profile is not an authentication or API permission boundary.

Use `discover_tools` or MCP `tools/list` to verify the count after startup.
The import banner can report the older count of 31 and is not a registration
check. The HTTP `/healthz` route is independent of the profile.

The [profile tests](../../tests/unit/test_tool_profile.py) pin the full tool-name
set and check the standard and minimal tiers. They opt out of the legacy
`.run()` compatibility wrapper in `tests/conftest.py` so FastMCP sees the real
function signatures. The [runtime tests](../../tests/test_mailgun_runtime.py)
exercise the HTTP factory with an MCP client.

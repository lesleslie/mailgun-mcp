# Mailgun MCP Server

[![Code style: crackerjack](https://img.shields.io/badge/code%20style-crackerjack-000042)](https://github.com/lesleslie/crackerjack)
[![Runtime: oneiric](https://img.shields.io/badge/runtime-oneiric-6e5494)](https://github.com/lesleslie/oneiric)
[![Framework: FastMCP 4](https://img.shields.io/badge/framework-FastMCP%204-0ea5e9)](https://github.com/PrefectHQ/fastmcp)
[![Python: 3.14+](https://img.shields.io/badge/python-3.14%2B-green)](https://www.python.org/downloads/)

An unofficial MCP server for sending email and working with Mailgun domains,
events, statistics, suppression lists, routes, templates, and webhooks.
It exposes a subset of the Mailgun API and currently uses the **US API endpoint**
(`api.mailgun.net`). EU-region accounts are not supported.

## Install and start

Use Python 3.14 or newer. From a source checkout, install with `uv sync`.
To install the published package in an existing Python environment, use
`python -m pip install mailgun-mcp`.

1. Supply `MAILGUN_API_KEY` through your shell or secret manager. For
   `send_message`, also export `MAILGUN_DOMAIN` set to the exact active sending
   domain listed in Mailgun, for example `mg.example.com`. A website's root
   domain is not a substitute for a registered sending subdomain. Other tools
   that need a domain take it as an argument.

2. Start the server:

   ```bash
   uv run python -m mailgun_mcp start  # source checkout
   python -m mailgun_mcp start         # installed package
   ```

   Use the same entry point with `status`, `health`, or `stop` to manage a server
   started this way. Startup checks that the key is present and long enough; it
   does not verify the key or sending permissions against Mailgun.

To run the HTTP app directly from a source checkout:

```bash
uv run python -m uvicorn mailgun_mcp.main:http_app --factory --host 127.0.0.1 --port 3039
```

Add `--reload` for development, or `--env-file .env` to load a local dotenv file
explicitly. For example, put `MAILGUN_DOMAIN=mg.example.com` in the ignored `.env`
and keep the API key in your environment. The `MAILGUN_MCP_HTTP_HOST` and
`MAILGUN_MCP_HTTP_PORT` environment variables configure the Oneiric CLI; with
Uvicorn, set the bind using its flags. Stop the direct Uvicorn process with
`Ctrl+C`, not the Oneiric `stop` command.

## Connect a client

The default Streamable HTTP endpoint is `http://127.0.0.1:3039/mcp`. For a
client that accepts a project `.mcp.json` with an `mcpServers` object, add:

```json
{
  "mcpServers": {
    "mailgun": {
      "type": "http",
      "url": "http://127.0.0.1:3039/mcp"
    }
  }
}
```

Start the server before connecting or reloading the client. The [Claude Code
marketplace plugin](https://github.com/lesleslie/www-mcp-servers) supplies its own
server entry and the `/mailgun-domains` and `/mailgun-events` commands. For sending,
call `send_message` directly.

Keep the listener on loopback and connect only trusted local clients. The local
MCP endpoint does not authenticate clients; tools use the API key of the server
process. Some tools send email, change delivery settings, or accept a file path
on the machine running the server. Do not expose the endpoint publicly.

### Check the connection without sending email

```bash
curl -fsS http://127.0.0.1:3039/healthz
```

`/healthz` is a liveness check, not a check of Mailgun credentials. Call
`discover_tools` to check MCP dispatch, then use `get_domains` to check that a
key with domain-read permissions can reach Mailgun. A send-only key may not
have that permission.

```python
import asyncio

from fastmcp import Client


async def main():
    async with Client("http://127.0.0.1:3039/mcp") as client:
        result = await client.call_tool("discover_tools", {})
        print(result.structured_content or result.content)


asyncio.run(main())
```

To send a real test message, use `send_message` with `from_email`, `to`,
`subject`, and `text`. Use a From address on the configured sending domain and
a recipient you control. Mailgun accepting the request means it queued the
message, not that it reached the inbox. Check the delivery event separately.
The current `attachment` argument takes a single server-local path; it does not
upload the file as a multipart attachment. Use the Mailgun API directly when
file upload is required.

## Tool profiles

Set `MAILGUN_TOOL_PROFILE` before starting the process. The profile controls
which tools the server exposes; it does not restrict the Mailgun API key.

| Profile | Tools including discovery | Groups |
| --- | ---: | --- |
| `minimal` | 1 | Discovery only |
| `standard` | 19 | Sending, domains, events, statistics, routes, and templates |
| `full` (default) | 34 | Standard plus suppression and webhook tools |

See the [tool profile rationale](docs/architecture/tool-profile-rationale.md)
for the registration details.

| Group | Tools |
| --- | --- |
| Discovery | `discover_tools` |
| Sending | `send_message` |
| Domains | `get_domains`, `get_domain`, `create_domain`, `verify_domain`, `delete_domain` |
| Events and statistics | `get_events`, `get_stats` |
| Suppressions | `get_bounces`, `add_bounce`, `delete_bounce`, `get_complaints`, `add_complaint`, `delete_complaint`, `get_unsubscribes`, `add_unsubscribe`, `delete_unsubscribe` |
| Routes | `get_routes`, `get_route`, `create_route`, `update_route`, `delete_route` |
| Templates | `get_templates`, `get_template`, `create_template`, `update_template`, `delete_template` |
| Webhooks | `get_webhooks`, `get_webhook`, `create_webhook`, `delete_webhook`, `verify_webhook_signature`, `notify_webhook_event` |

## Troubleshoot forwarding

- Check `get_routes` for the recipient match, destination and route priority.
- Query `get_events` for the affected domain and look at each item's
  `delivery-status` and `severity`. For gateways such as Gmail, the full SMTP
  reply distinguishes a spam block from a sender-verification error or a delay.
  A temporary failure may later be delivered; don't count each retry as a lost
  message. A delivered event means the receiving server accepted the mail, not
  that it reached the inbox.
- `get_events` returns one Mailgun page per call. Use the Mailgun Control Panel
  or the [Mailgun API](https://documentation.mailgun.com/docs/mailgun/api-reference/send/mailgun/)
  for a complete paginated audit.
- This server cannot open support tickets. Use **Support** in the Mailgun
  Control Panel, and include the domain, UTC timestamps, event IDs, the exact
  SMTP replies, and a comparable successful delivery if available. Redact
  mailbox addresses and never share API keys.

## Develop

Run `uv run pytest` and `uv run crackerjack run -v` from the project root.
Tests mock the Mailgun API; the runtime tests exercise MCP calls with
a real HTTPX2 client and a mock transport. See [AGENTS.md](AGENTS.md) for
repository conventions and [CHANGELOG.md](CHANGELOG.md) for release history.

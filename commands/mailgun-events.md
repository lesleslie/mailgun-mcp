---
description: Fetch Mailgun delivery events and aggregate statistics for a domain.
argument-hint: events <domain> [--event TYPE] [--begin EPOCH] [--end EPOCH] [--limit N] [--ascending yes|no] | stats <domain> --event <event[,event...]> --start RFC2822 [--end RFC2822] [--resolution hour|day|month] [--duration 30d|7d|...]
allowed-tools: mcp__mailgun__get_events, mcp__mailgun__get_stats
---

# /mailgun-events

Query Mailgun event logs (`get_events`) and aggregate statistics (`get_stats`) for a single domain.

## Usage

`/mailgun-events <mode> <domain> [flags...]`

Two modes:

- `events`: fetch raw event log entries.
- `stats`: fetch aggregate counters grouped by resolution bucket.

### Events mode

`/mailgun-events events <domain> [--event <type>] [--begin EPOCH] [--end EPOCH] [--limit N] [--ascending yes|no]`

- `--event`: one event filter per call. Common values include `accepted`, `delivered`, `opened`, `clicked`, `complained`, `unsubscribed`, and `failed`. Use `failed` for delivery failures; query each type separately when comparing outcomes.
- `--begin` / `--end`: timestamps in Unix epoch seconds. The tool does not supply its own default window; available history depends on Mailgun retention.
- `--limit`: page size, default 100 and Mailgun maximum 300. This tool returns one page.
- `--ascending`: `yes` returns oldest first; use `no` for newest first. Pass it explicitly when omitting `--end`.

### Stats mode

`/mailgun-events stats <domain> --event <event[,event...]> --start RFC2822 [--end RFC2822] [--resolution hour|day|month] [--duration 30d|7d|...]`

- `--event`: required, comma-separated list of event types to aggregate (same vocabulary as `events` mode).
- `--start`: required, RFC 2822 timestamp.
- `--end`: optional, RFC 2822 timestamp (defaults to "now").
- `--resolution`: bucket size (`hour`, `day`, `month`).
- `--duration`: shortcut window like `30d`, `7d`, `1h`. The MCP tool passes it through to Mailgun; `--start` is still required by the tool.

## Workflow

1. Confirm the exact Mailgun domain to inspect (use `/mailgun-domains get <domain>` if unsure).
2. For `events`, pass `domain_name` and the requested filters to `mcp__mailgun__get_events`. Report the returned `items` as a page, not a total for the period. For delivery failures, distinguish temporary retries from final outcomes and include the SMTP diagnostic.
3. For `stats`, pass `domain_name`, `event` as a list, `start`, and any optional filters to `mcp__mailgun__get_stats`. Report the time-bucketed counters.

## Prerequisites

- `MAILGUN_API_KEY` must be set. The `domain_name` argument is the sending domain (e.g. `mg.example.com`), not the API root domain.

## Example

```
/mailgun-events events mg.example.com --event failed --ascending no --limit 50
/mailgun-events stats mg.example.com --event delivered,opened --start "Thu, 01 Jan 2026 00:00:00 -0000" --resolution day
```

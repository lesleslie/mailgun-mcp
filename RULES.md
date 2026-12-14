# Mailgun MCP development rules

[AGENTS.md](AGENTS.md) is the source of truth for repository conventions.
Use the [README](README.md) for server commands and client configuration.

- Target Python 3.14+. Use `uv` and the versions specified in `pyproject.toml`
  and `uv.lock`. Keep dependencies focused and allow the lockfile to pin exact
  versions.
- Match surrounding code. Keep async handlers small, use explicit type hints,
  and explain non-obvious behaviour with concise docstrings or comments.
- Test behaviour at the public tool boundary. Use `httpx2.MockTransport` for
  request and response integration tests and `tmp_path` for temporary files.
  Cover rejected inputs and upstream errors as well as successful calls.
- Run `uv run pytest` and `uv run crackerjack run -v` before pushing. Ruff
  handles formatting and lint, and ty checks types. Crackerjack is the quality
  runner; `python -m mailgun_mcp` runs the server CLI, not quality checks.
- Keep API keys, real message data and local dotenv files out of commits.
  Validate tool inputs, avoid logging secrets, and don't use live credentials
  in the test suite.

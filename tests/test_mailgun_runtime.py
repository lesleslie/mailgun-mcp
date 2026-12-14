"""Runtime integration test for Mailgun MCP Server.

This test verifies the Oneiric runtime integration is working correctly.
Tests import paths, configuration loading, and basic lifecycle operations.
"""

import base64
from urllib.parse import parse_qs

import httpx2
import pytest
from fastmcp import Client, FastMCP
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.utilities.asgi_transport import StreamingASGITransport, run_asgi_lifespan

from mailgun_mcp import main


# Test 1: Verify Oneiric modules can be imported
def test_oneiric_imports():
    """Test that Oneiric runtime modules are accessible."""
    # Core CLI imports
    from oneiric.core.cli import MCPServerCLIFactory
    from oneiric.core.config import OneiricMCPConfig
    from oneiric.runtime.cache import RuntimeCacheManager
    from oneiric.runtime.mcp_health import (
        HealthCheckResponse,
        HealthMonitor,
        HealthStatus,
    )

    # Runtime imports
    from oneiric.runtime.snapshot import RuntimeSnapshotManager

    # Verify classes exist
    assert MCPServerCLIFactory is not None
    assert OneiricMCPConfig is not None
    assert RuntimeSnapshotManager is not None
    assert RuntimeCacheManager is not None
    assert HealthMonitor is not None
    assert HealthStatus is not None
    assert HealthCheckResponse is not None


# Test 2: Verify MailgunConfig configuration class
def test_mailgun_config():
    """Test that MailgunConfig can be instantiated."""
    from mailgun_mcp.__main__ import MailgunConfig

    # Create configuration with defaults
    config = MailgunConfig()

    # Verify default values
    assert config.http_port == 3039
    assert config.http_host == "127.0.0.1"
    assert config.enable_http_transport is True
    assert config.cache_dir is None or config.cache_dir == ".oneiric_cache"


# Test 3: Verify MailgunMCPServer can be created
def test_mailgun_server_creation():
    """Test that MailgunMCPServer can be instantiated."""
    from mailgun_mcp.__main__ import MailgunConfig, MailgunMCPServer

    # Create configuration
    config = MailgunConfig()

    # Create server instance
    server = MailgunMCPServer(config)

    # Verify runtime components are initialized
    assert server.config is not None
    assert server.snapshot_manager is not None
    assert server.cache_manager is not None
    assert server.health_monitor is not None
    assert server.mcp is not None


# Test 4: Verify health check can be executed
@pytest.mark.asyncio
async def test_mailgun_health_check():
    """Test that health check method works."""
    from mailgun_mcp.__main__ import MailgunConfig, MailgunMCPServer

    # Create server
    config = MailgunConfig()
    server = MailgunMCPServer(config)

    # Execute health check
    health_response = await server.health_check()

    # Verify response structure
    assert health_response is not None
    assert hasattr(health_response, "status")
    assert hasattr(health_response, "components")
    assert len(health_response.components) > 0


# Test 5: Verify cache directory can be configured
def test_cache_directory_configuration():
    """Test that custom cache directory can be set."""
    from mailgun_mcp.__main__ import MailgunConfig

    # Create config with custom cache dir
    config = MailgunConfig(cache_dir="/tmp/test_cache")

    # Verify cache directory is set
    assert config.cache_dir == "/tmp/test_cache"


# Test 6: Verify CLI factory can be created
def test_cli_factory_creation():
    """Test that MCPServerCLIFactory can be created for Mailgun."""
    from oneiric.core.cli import MCPServerCLIFactory

    from mailgun_mcp.__main__ import MailgunConfig, MailgunMCPServer

    # Create CLI factory
    cli_factory = MCPServerCLIFactory(
        server_class=MailgunMCPServer,
        config_class=MailgunConfig,
        name="mailgun-mcp",
        use_subcommands=True,
        legacy_flags=False,
        description="Mailgun MCP Server - Email management via Mailgun API",
    )

    # Verify factory configuration
    assert cli_factory.server_class == MailgunMCPServer
    assert cli_factory.config_class == MailgunConfig
    assert cli_factory.name == "mailgun-mcp"
    assert cli_factory.use_subcommands is True
    assert cli_factory.legacy_flags is False


# Test 7: Verify environment prefix configuration
def test_environment_prefix():
    """Test that environment variable prefix is correctly configured."""
    from mailgun_mcp.__main__ import MailgunConfig

    # Check Config class attributes
    assert hasattr(MailgunConfig.Config, "env_prefix")
    assert MailgunConfig.Config.env_prefix == "MAILGUN_MCP_"


@pytest.mark.no_tool_wrapper
@pytest.mark.parametrize("status_code", [200, 401])
async def test_mcp_tools_send_authenticated_mailgun_requests(
    monkeypatch: pytest.MonkeyPatch, status_code: int
) -> None:
    key = "fixture-mailgun-api-key"
    domain = "mg.example.test"
    monkeypatch.setenv("MAILGUN_API_KEY", key)
    monkeypatch.setenv("MAILGUN_DOMAIN", domain)
    monkeypatch.setenv("MAILGUN_TOOL_PROFILE", "full")
    responses = {
        ("GET", "/v3/domains"): {"items": [{"name": domain}]},
        ("POST", f"/v3/{domain}/messages"): {"id": "fixture-message"},
    }
    requested: list[tuple[str, str]] = []

    def mailgun(request: httpx2.Request) -> httpx2.Response:
        assert request.url.host == "api.mailgun.net"
        token = base64.b64encode(f"api:{key}".encode()).decode()
        assert request.headers["Authorization"] == f"Basic {token}"
        endpoint = request.method, request.url.path
        requested.append(endpoint)
        if request.method == "POST":
            form = parse_qs(request.content.decode())
            assert form["from"] == [f"sender@{domain}"]
            assert form["to"] == ["recipient@example.test"]
        if status_code == 401:
            return httpx2.Response(401, text="Invalid API key")
        return httpx2.Response(200, json=responses[endpoint])

    async_client = httpx2.AsyncClient
    monkeypatch.setattr(
        main.httpx,
        "AsyncClient",
        lambda: async_client(transport=httpx2.MockTransport(mailgun)),
    )
    server = FastMCP("Mailgun smoke test")
    await main.apply_mailgun_tool_profile(server)
    async with Client(server) as client:
        domains = await client.call_tool("get_domains", {})
        assert requested == [("GET", "/v3/domains")]
        if status_code == 401:
            assert "401" in domains.structured_content["error"]["message"]
            assert key not in str(domains.structured_content)
            return
        assert domains.structured_content == responses[requested[0]]

        sent = await client.call_tool(
            "send_message",
            {
                "from_email": f"sender@{domain}",
                "to": "recipient@example.test",
                "subject": "Smoke test",
                "text": "No email is sent by this test.",
            },
        )
        assert requested == [("GET", "/v3/domains"), ("POST", f"/v3/{domain}/messages")]
        assert sent.structured_content == {"id": "fixture-message"}


@pytest.mark.no_tool_wrapper
@pytest.mark.parametrize(("profile", "tool_count"), [("full", 34), ("minimal", 1)])
async def test_uvicorn_factory_serves_profile_tools(
    monkeypatch: pytest.MonkeyPatch, profile: str, tool_count: int
) -> None:
    monkeypatch.setenv("MAILGUN_API_KEY", "fixture-mailgun-api-key")
    monkeypatch.setenv("MAILGUN_TOOL_PROFILE", profile)
    app = main.http_app()

    def http_client_factory(**kwargs):
        return httpx2.AsyncClient(transport=StreamingASGITransport(app), **kwargs)

    transport = StreamableHttpTransport(
        url="http://testserver/mcp", httpx_client_factory=http_client_factory
    )
    async with run_asgi_lifespan(app), Client(transport) as client:
        names = {tool.name for tool in await client.list_tools()}
        assert len(names) == tool_count
        assert ("send_message" in names) == (profile == "full")
        discovery = await client.call_tool("discover_tools", {})
        assert discovery.structured_content or discovery.content


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])

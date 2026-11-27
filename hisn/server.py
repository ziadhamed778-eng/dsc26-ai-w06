from __future__ import annotations

from mcp.server import MCPServer

from hisn.retrieval import search_runbooks as _search_runbooks
from hisn.tools import lookup_asset as _lookup_asset
from hisn.tools import related_alerts as _related_alerts

server = MCPServer("hisn-triage")


@server.tool()
def lookup_asset(host: str) -> dict:
    """Look up an asset by hostname to retrieve owner, criticality, and environment."""
    return _lookup_asset(host)


@server.tool()
def search_runbooks(query: str, k: int = 3) -> list[dict]:
    """Search incident response runbooks and return the top matching entries."""
    return _search_runbooks(query, k=k)


@server.tool()
def related_alerts(
    rule_id: str,
    agent: str,
    around: str,
    window_minutes: int = 60,
) -> dict:
    """Count and list related alerts for the same rule ID and agent within a lookback window."""
    return _related_alerts(rule_id, agent, around, window_minutes=window_minutes)


if __name__ == "__main__":
    server.run()
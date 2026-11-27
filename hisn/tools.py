from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path

from hisn.retrieval import search_runbooks

_DATA_DIR = Path(__file__).parent / "data"
_ASSETS_PATH = _DATA_DIR / "assets.json"
_ALERTS_PATH = _DATA_DIR / "alerts.jsonl"


def _parse_iso(ts: str) -> datetime:
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    return datetime.fromisoformat(ts)


def lookup_asset(host: str) -> dict:
    assets = json.loads(_ASSETS_PATH.read_text(encoding="utf-8"))
    target = host.strip().lower()
    for asset in assets:
        if str(asset.get("host", "")).strip().lower() == target:
            result = dict(asset)
            result["known"] = True
            return result
    return {"host": host, "known": False}


def related_alerts(
    rule_id: str,
    agent: str,
    around: str,
    window_minutes: int = 60,
) -> dict:
    if isinstance(window_minutes, bool) or not isinstance(window_minutes, int):
        raise ValueError("window_minutes must be an integer between 1 and 1440")
    if not (1 <= window_minutes <= 1440):
        raise ValueError("window_minutes must be between 1 and 1440")

    end_dt = _parse_iso(around)
    start_dt = end_dt - timedelta(minutes=window_minutes)
    rule_str = str(rule_id)
    agent_norm = agent.strip().lower()

    alert_ids: list[str] = []
    with _ALERTS_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            alert = json.loads(line)
            a_rule = str(alert.get("rule", {}).get("id", ""))
            a_agent = str(alert.get("agent", {}).get("name", "")).strip().lower()
            if a_rule != rule_str or a_agent != agent_norm:
                continue
            a_dt = _parse_iso(alert["timestamp"])
            if start_dt <= a_dt <= end_dt:
                alert_ids.append(alert["id"])

    return {"count": len(alert_ids), "alert_ids": alert_ids}


TOOLS: dict = {
    "lookup_asset": lookup_asset,
    "search_runbooks": search_runbooks,
    "related_alerts": related_alerts,
}

TOOL_SCHEMAS: list[dict] = [
    {
        "name": "lookup_asset",
        "description": "Look up an asset by hostname to get its owner, criticality, and environment.",
        "input_schema": {
            "type": "object",
            "properties": {
                "host": {
                    "type": "string",
                    "description": "Hostname of the asset to look up.",
                }
            },
            "required": ["host"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_runbooks",
        "description": "Search incident response runbooks for procedures matching a query.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query describing the alert or security incident.",
                },
                "k": {
                    "type": "integer",
                    "description": "Maximum number of runbooks to return (clamped to 1-10).",
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "related_alerts",
        "description": "Find alerts with the same rule ID and agent within a time window ending at the given timestamp.",
        "input_schema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "Wazuh rule ID to match.",
                },
                "agent": {
                    "type": "string",
                    "description": "Agent hostname to match (case-insensitive).",
                },
                "around": {
                    "type": "string",
                    "description": "End timestamp in ISO-8601 format (ending in Z).",
                },
                "window_minutes": {
                    "type": "integer",
                    "description": "Lookback window in minutes (1 to 1440, default 60).",
                },
            },
            "required": ["rule_id", "agent", "around"],
            "additionalProperties": False,
        },
    },
]
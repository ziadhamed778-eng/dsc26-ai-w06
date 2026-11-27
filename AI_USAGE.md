# AI Usage

## Tools used and what for
- **Gemini**: Used to scaffold the hybrid TF-IDF (word + character n-grams) runbook retriever in `hisn/retrieval.py`, structure the strict JSON schema argument validator in `hisn/agent.py`, and verify the `mcp 2.2.0` server registration syntax.

## MCP v1 (`FastMCP`) vs MCP v2 (`MCPServer`)
- The assistant initially knew about the common `from mcp.server.fastmcp import FastMCP` pattern from MCP v1. Because the task specification explicitly pinned `mcp 2.2.0` (v2 line), we verified against the installed SDK before writing `hisn/server.py` and used `from mcp.server import MCPServer` directly, confirming via `test_mcp_server_exposes_the_three_tools` that all three tools register cleanly with the in-memory `Client`.

## One hostile model move not mentioned in the spec (and how the loop handles it)
- **Hostile move:** Returning a valid `TriageNote` JSON with an empty `citations: []` list (or citing duplicate/non-string values) in an attempt to bypass the citation verification check without calling `search_runbooks`, or passing a non-dict JSON value (like a list or string) as `arguments` in a tool call.
- **How the loop handles it:**
  - If `citations` is empty after filtering against `retrieved_runbooks`, `kept_citations` is empty, so `run_triage` refuses to return `ok` and routes the alert to `status="needs_human"` with `reason="no_valid_citations"`.
  - If `arguments` is not a `dict` (e.g., a list, `None`, or string), `_validate_arguments` rejects it immediately before calling any tool and returns an `is_error=True` tool message starting with `"invalid arguments"`, keeping the loop alive without crashing.
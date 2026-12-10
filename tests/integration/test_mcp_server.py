"""Pruebas de humo del servidor MCP.

Se omiten si el extra opcional ``mcp`` no está instalado. No arrancan el
transporte stdio: ejercitan el registro de herramientas y la llamada directa
que usa el SDK, suficiente para detectar errores de importación o de contrato.
"""

from __future__ import annotations

import asyncio
import json

import pytest

mcp_server = pytest.importorskip("threat_triage.adapters.mcp_server")

EXPECTED_TOOLS = {
    "search_logs",
    "detect_threats",
    "triage_finding",
    "verify_claim",
    "list_rules",
}


def test_mcp_exposes_the_expected_tools() -> None:
    tools = asyncio.run(mcp_server.server.list_tools())

    assert {tool.name for tool in tools} == EXPECTED_TOOLS


def test_mcp_tools_return_structured_json() -> None:
    mcp_server._reset_state()

    result = asyncio.run(
        mcp_server.server.call_tool(
            "verify_claim",
            {"event_id": "nginx-000016", "quote": "union select"},
        )
    )
    payload = json.loads(result.content[0].text)

    assert payload["ok"] is True
    assert payload["verified"] is True
    assert payload["event_id"] == "nginx-000016"


def test_mcp_triage_uses_mock_and_verifier() -> None:
    mcp_server._reset_state()

    result = asyncio.run(
        mcp_server.server.call_tool(
            "triage_finding",
            {"finding_id": "nginx-000016:SQLI-001"},
        )
    )
    payload = json.loads(result.content[0].text)

    assert payload["ok"] is True
    assert payload["decision"] == "escalated"
    assert payload["claims_verified"] == 1
    assert payload["claims_rejected"] == 1

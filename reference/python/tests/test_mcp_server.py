# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Exchange Protocol project.
"""The MCP binding end to end, in process."""
import asyncio
import json

import pytest

pytest.importorskip("mcp.server.mcpserver")

from mcp.client.client import Client  # noqa: E402

from cxp_reference.demo import load_callers  # noqa: E402
from cxp_reference.mcp_server import build_server  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def test_tools_and_capabilities(providers, monkeypatch, conformant):
    monkeypatch.setenv("CXP_PRINCIPAL", "user:dev")
    server = build_server(providers["lineage"], load_callers())

    async def go():
        async with Client(server) as c:
            names = {t.name for t in (await c.list_tools()).tools}
            caps = json.loads((await c.read_resource("cxp://capabilities")).contents[0].text)
            res = await c.call_tool("cxp_get_context_subgraph", {
                "anchorId": "urn:wolfpack:lin:dataset:finance.revenue_daily",
                "perspective": "TechnicalBuilder",
                "asOfTime": "2026-09-30T00:00:00Z",
            })
            return names, caps, res

    names, caps, res = run(go())
    assert names == {"cxp_get_context_subgraph", "cxp_continue_subgraph"}
    assert caps["temporalCompleteness"] == "current_only"
    assert not res.is_error
    env = res.structured_content.get("result", res.structured_content)
    conformant(env)
    assert env["compiledFor"]["principal"] == "user:dev"
    assert env["compiledFor"]["authMethod"] == "stdio-env"
    assert env["requestHandling"]["asOfTime"]["status"] == "not_supported"


def test_no_identity_no_context(providers, monkeypatch):
    monkeypatch.delenv("CXP_PRINCIPAL", raising=False)
    server = build_server(providers["semantic"], load_callers())

    async def go():
        async with Client(server) as c:
            return await c.call_tool("cxp_get_context_subgraph", {"anchorId": "urn:wolfpack:sem:metric:net_revenue"})

    res = run(go())
    assert res.is_error

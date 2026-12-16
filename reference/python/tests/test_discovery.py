# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Exchange Protocol project.
"""RFC 0003: capability documents, the vocabulary, and discovery over MCP."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
SPEC = REPO / "spec"
CAPS_SCHEMA = json.loads((SPEC / "cxp-v0.2-capabilities.schema.json").read_text())
ENV_SCHEMA = json.loads((SPEC / "cxp-v0.2-envelope.schema.json").read_text())
VOCAB = json.loads((SPEC / "cxp-v0.2-vocabulary.json").read_text())


@pytest.mark.parametrize("name", ["semantic", "lineage"])
def test_reference_capability_documents_conform(providers, name):
    from cxp_conform import check_capability_document, load_vocabulary
    from cxp_reference.mcp_server import capability_document

    load_vocabulary(REPO)
    assert check_capability_document(capability_document(providers[name]), CAPS_SCHEMA) == []


def test_vocabulary_matches_the_schemas():
    """Closed lists in the schemas and the vocabulary must name the same terms."""
    env = ENV_SCHEMA["$defs"]
    assert list(VOCAB["domains"]) == env["GraphEntity"]["properties"]["domain"]["enum"]
    assert list(VOCAB["temporalCompleteness"]) == env["SourceCapabilities"]["properties"]["temporalCompleteness"]["enum"]
    assert list(VOCAB["sourceTiers"]) == env["SourceCapabilities"]["properties"]["sourceTier"]["enum"]
    assert list(VOCAB["disclosureModes"]) == env["Constraints"]["properties"]["disclosureMode"]["enum"]
    assert list(VOCAB["hintOutcomes"]) == env["HintOutcome"]["properties"]["status"]["enum"]
    assert CAPS_SCHEMA["$defs"]["RequestHintName"]["anyOf"][0]["enum"] == list(VOCAB["requestHints"])
    assert CAPS_SCHEMA["$defs"]["PerspectiveId"] == env["PerspectiveId"]
    # Every scope key the envelope defines has a hint of the same name.
    for key in env["Scope"]["properties"]:
        assert f"scope.{key}" in VOCAB["requestHints"], key


def test_vocabulary_markdown_is_current():
    subprocess.run([sys.executable, str(SPEC / "tools" / "render_vocabulary.py"), "--check"], check=True)


def test_explain_hints_flags_unknown_names(providers):
    from cxp_reference.discovery import explain_hints

    doc = {"supportedRequestHints": ["asOfTime", "scope.x_careSetting", "scope.region"]}
    terms = explain_hints(doc, VOCAB)
    assert [t.known for t in terms] == [True, False, False]
    assert "Extension" in terms[1].meaning and "invalid" in terms[2].meaning


def test_consumer_discovers_and_calls_providers_over_mcp(providers, who, conformant):
    pytest.importorskip("mcp.server.mcpserver")
    from mcp.client.client import Client

    from cxp_reference.demo import load_callers
    from cxp_reference.discovery import call_subgraph, discover
    from cxp_reference.mcp_server import build_server

    callers = load_callers()
    servers = {name: build_server(p, callers, identify=lambda: who("user:dev")) for name, p in providers.items()}

    async def go():
        async with Client(servers["semantic"]) as sem, Client(servers["lineage"]) as lin:
            directory = await discover({"semantic": sem, "lineage": lin}, schema=CAPS_SCHEMA)
            doc, session = directory.entry_for_anchor("urn:wolfpack:lin:dataset:finance.revenue_daily")
            env = await call_subgraph(session, "urn:wolfpack:lin:dataset:finance.revenue_daily",
                                      perspective="TechnicalBuilder", asOfTime="2026-09-30T00:00:00Z")
            return directory, doc, session is lin, env

    directory, doc, routed_to_lineage, env = asyncio.run(go())
    assert routed_to_lineage
    assert doc["temporalCompleteness"] == "current_only" and "asOfTime" not in doc["supportedRequestHints"]
    conformant(env)
    # The provider did what its document said: it cannot answer as of a past time.
    assert env["requestHandling"]["asOfTime"]["status"] == "not_supported"
    assert directory.for_anchor("urn:other:thing") is None


def test_discovery_rejects_a_bad_document():
    from cxp_reference.discovery import InvalidCapabilityDocument, check_document

    bad = json.loads((REPO / "conformance/fixtures/capabilities/invalid/invalid_missing_authority.json").read_text())
    with pytest.raises(InvalidCapabilityDocument):
        check_document(bad, CAPS_SCHEMA)


def test_a2a_agent_card_carries_a_valid_capability_document():
    from cxp_conform import check_capability_document, load_vocabulary

    load_vocabulary(REPO)
    card = json.loads((REPO / "bindings/a2a/a2a-agent-card.json").read_text())["agentCardExtensionExample"]
    ext = [e for e in card["capabilities"]["extensions"] if e["uri"].startswith("https://specs.odpi.org/cxp/")]
    assert len(ext) == 1
    assert check_capability_document(ext[0]["params"], CAPS_SCHEMA) == []

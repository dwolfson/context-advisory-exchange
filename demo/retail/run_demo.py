#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Exchange Protocol project.
"""Walk through the five Wolfpack demo scenes and print what each caller gets.

    pip install pydantic jsonschema
    python3 demo/retail/run_demo.py
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "reference" / "python"), str(REPO / "sdk" / "python")]

from cxp_reference import NotFound, SubGraphRequest  # noqa: E402
from cxp_reference.consumer import Directory, assemble  # noqa: E402
from cxp_reference.demo import caller, load_providers  # noqa: E402
from cxp_reference.mcp_server import capability_document  # noqa: E402

NET_REVENUE = "urn:wolfpack:sem:metric:net_revenue"
ORDERS_EU = "urn:wolfpack:lin:dataset:sales.orders_eu"
REVENUE_DAILY = "urn:wolfpack:lin:dataset:finance.revenue_daily"
EU_CLV = "urn:wolfpack:sem:metric:eu_customer_lifetime_value"

P = load_providers()
SEM, LIN = P["semantic"], P["lineage"]


def heading(text):
    print(f"\n=== {text} ===")


def names(env):
    return [e.get("name", e["id"]) for e in env["subGraph"]["entities"]]


heading("Scene 1: grounding plus policy (Ana asks about Net Revenue)")
env = SEM.get_subgraph(SubGraphRequest(NET_REVENUE), caller("user:ana", "agent:finance-copilot"))
m = env["subGraph"]["rootAnchor"]["facets"]["ossie.metric.v1"]
print("formula:   ", m["formula"])
print("ai_context:", m["ai_context"])
print("neighbours:", names(env))
for mk in env["subGraph"]["continuationMarkers"]:
    print(f"marker:     {mk['targetStubId']} -> {mk['resolutionUri']} ({mk['reasonTruncated']})")
print("compiledFor:", env["compiledFor"])

heading("Scene 2: different callers, honest exclusions (EU orders)")
for who in ("user:ana", "user:marta"):
    env = LIN.get_subgraph(SubGraphRequest(ORDERS_EU, maxHops=1), caller(who))
    print(f"{who:11} sees {names(env)}; excluded: {env['manifest']['excluded']}")
for mode in ("count_only", "opaque_filtered"):
    env = LIN.get_subgraph(SubGraphRequest(ORDERS_EU, maxHops=1, disclosureMode=mode), caller("user:ana"))
    print(f"user:ana    under {mode}: excluded = {env['manifest']['excluded']}")
for anchor in (EU_CLV, "urn:wolfpack:sem:metric:no_such_metric"):
    try:
        SEM.get_subgraph(SubGraphRequest(anchor), caller("user:ana"))
    except NotFound:
        print(f"user:ana    asking for {anchor.rsplit(':', 1)[1]}: not found (same answer either way)")

heading("Scene 3: as-of replay and caching (the Q3 restatement)")
for as_of in ("2026-09-30T00:00:00Z", None):
    env = SEM.get_subgraph(SubGraphRequest(NET_REVENUE, asOfTime=as_of), caller("user:ana"))
    v = next(i for i in env["manifest"]["included"] if i["id"] == NET_REVENUE)["version"]
    print(f"as of {as_of or 'now':22} v{v}: {env['subGraph']['rootAnchor']['facets']['ossie.metric.v1']['formula']}")
SEM.get_subgraph(SubGraphRequest(NET_REVENUE, asOfTime="2026-09-30T00:00:00Z"), caller("user:ana"))
print(f"semantic cache: {SEM.cache_hits} hit(s), {SEM.cache_misses} miss(es)")
env = LIN.get_subgraph(SubGraphRequest(REVENUE_DAILY, asOfTime="2026-09-30T00:00:00Z"), caller("user:ana"))
print("lineage provider on asOfTime:", env["requestHandling"]["asOfTime"])

heading("Scene 4: federation (Net Revenue down to the pipeline)")
directory = Directory(list(P.values()), capability_document)
result = assemble(directory, NET_REVENUE, caller("user:dev"))
print(f"{len(result.envelopes)} envelopes from", [e["sourceCapabilities"]["sourceTier"] for e in result.envelopes])
for rel in result.relationships:
    print(f"  {rel['sourceId'].rsplit(':', 1)[1]} -{rel['predicate']}-> {rel['targetId'].rsplit(':', 1)[1]} [{rel['verificationState']}]")

heading("Scene 5: discovery and fallback")
for p in P.values():
    doc = capability_document(p)
    print(f"{doc['provider']['name']}: authority {doc['authority']['idPrefixes']}, hints {doc['supportedRequestHints']}")
env = LIN.get_subgraph(SubGraphRequest(
    REVENUE_DAILY,
    perspective="urn:example:perspective:ClinicalReviewer",
    question={"text": "Is EU revenue complete for Q3?"},
    scope={"locations": ["EU"], "organizations": ["Finance"]},
), caller("user:marta"))
print("requestHandling:", json.dumps(env["requestHandling"], indent=2))

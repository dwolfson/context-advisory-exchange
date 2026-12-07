# Context Exchange Protocol (CXP)

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Spec Version](https://img.shields.io/badge/Spec-v0.1.0--mvp-emerald.svg)](spec/cxp-v0.1-envelope.schema.json)

**An open, vendor-neutral specification and SDK suite for exchanging bounded, policy-governed semantic context sub-graphs across AI agents (MCP, A2A) and enterprise metadata fabrics (Apache Ossie, Bitol ODCS/ODPS, OpenLineage, ODPi Egeria).**

---

## Why CXP?

Modern agent protocols such as the **Model Context Protocol (MCP)** and **Google Agent-to-Agent (A2A)** solve *transport and remote execution* (how agents invoke tools and hand off tasks). However, when context payloads are passed as flat text blobs or untyped JSON, agents lose:

1. **Semantic Grounding:** Canonical metric definitions and business rules (e.g., Apache Ossie models) that prevent metric drift.
2. **Multi-Layered Provenance:** Column-level execution lineage (OpenLineage) and whether declared dependencies match runtime reality (`verifiedByLineage` vs. `unverifiedException`).
3. **Policy & Sovereignty Bounds:** Usage restrictions (W3C ODRL, Bitol ODCS/ODPS) and PII redaction enforced *before* context enters an LLM prompt window.
4. **Graph Bounds & Perspective Lenses:** Extracting a minimum sufficient sub-graph tailored to the caller's role (`BusinessConsumer`, `TechnicalBuilder`, `GovernanceAuditor`) with hop budgets and lazy `ProxyContinuationMarker` pointers instead of dumping entire enterprise graphs.

CXP sits as the **semantic & governance payload layer** carried inside MCP Resources/Tools, A2A Task Artifacts, and Dataspace transfers.

---

## Repository Structure

```text
context-exchange-protocol/
├── README.md
├── GOVERNANCE.md
├── spec/
│   └── cxp-v0.1-envelope.schema.json   # Normative JSON Schema (Draft 2020-12)
├── profiles/
│   └── profiles.md                     # Domain facet mappings (Ossie, ODCS, OpenLineage, ODRL)
├── bindings/
│   ├── mcp/mcp-binding.json            # MCP Resource URI template & tool definitions
│   └── a2a/a2a-agent-card.json         # Google A2A AgentCard extension & Artifact wrapper
├── sdk/
│   └── python/
│       └── cxp_sdk/
│           ├── __init__.py
│           └── models.py               # Zero-dependency Pydantic v2 models, validator & ODRL redactor
└── examples/
    └── metric_trust_arr_audit.json     # Worked v0.1 payload (ARR variance + unverifiedException)
```

---

## Quickstart (Python SDK)

```python
import json
from cxp_sdk.models import CxpEnvelope, apply_perspective_filter

with open("examples/metric_trust_arr_audit.json") as f:
    raw = json.load(f)

envelope = CxpEnvelope.model_validate(raw)
filtered = apply_perspective_filter(envelope)
print(filtered.model_dump_json(indent=2))
```

---

## Relationship to ODPi Egeria & Adjacent Standards

* **Transport Carriers:** MCP (AAIF), Google A2A
* **Domain Profiles:** Apache Ossie (ASF Incubating), Bitol ODCS/ODPS (LF AI & Data), OpenLineage (LF AI & Data), W3C ODRL
* **Reference Federation Engine:** [ODPi Egeria](https://github.com/odpi/egeria) provides an enterprise-scale reference runtime for federated harvesting, GUID deduplication, lineage reconciliation, and CXP sub-graph serving—while CXP itself remains 100% dependency-free and implementable by any catalog, semantic layer, or agent framework.

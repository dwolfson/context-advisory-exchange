# Google Agent-to-Agent (A2A) Binding (`/bindings/a2a`)

When an orchestrator agent delegates a task to a specialized domain agent over Google A2A, CXP provides a structured, policy-checked context payload so the receiving agent does not start from scratch or ingest an unfiltered data dump.

## Contents
* **`a2a-agent-card.json`** — Example `AgentCard` that declares the CXP extension in `capabilities.extensions`. The extension's `params` is the provider's [capability document](../../spec/cxp-v0.2-capabilities.schema.json), the same object an MCP provider serves at `cxp://capabilities`, with every name defined in the [vocabulary](../../spec/VOCABULARY.md). The card also has an OAuth 2 security scheme. Callers authenticate with the card's `securitySchemes`; credentials never travel inside CXP payloads.

## Task Artifact Exchange
CXP sub-graphs are transmitted inside A2A `Artifact` blocks using:
* **`mimeType`:** `application/vnd.cxp.subgraph+json`
* **`schema`:** `https://specs.odpi.org/cxp/v0.2/cxp-envelope.schema.json`

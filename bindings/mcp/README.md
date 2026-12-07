# Model Context Protocol (MCP) Binding (`/bindings/mcp`)

This binding enables MCP hosts (such as Claude Desktop, Cursor, or custom agent runtimes) to fetch a complete, perspective-filtered context sub-graph in a single round trip instead of stitching together dozens of fragmented catalog tool calls.

## Contents
* **`mcp-binding.json`** — Normative MCP Resource URI template and tool input schemas.

## Primitives
1. **Resource Template:** `cxp://subgraph/{anchorId}?perspective={perspective}&maxHops={maxHops}&asOf={asOfTime}` (MIME type: `application/vnd.cxp.subgraph+json`).
2. **Tool `cxp_get_context_subgraph`:** Fetches a bounded sub-graph around `anchorId` projected for `BusinessConsumer`, `TechnicalBuilder`, or `GovernanceAuditor`.
3. **Tool `cxp_continue_subgraph`:** Resolves a `ProxyContinuationMarker.resolutionUri` when an agent's reasoning path needs deeper upstream or downstream lineage.

# Wire Transport & Agent Protocol Bindings (`/bindings`)

CXP is a **semantic and governance payload protocol**, not a competing RPC transport. This directory defines how CXP sub-graph envelopes are advertised, requested, and carried across existing agent and dataspace transports.

## Subdirectories
* **[`mcp/`](mcp/README.md)** — Model Context Protocol (MCP) Resource URI templates (`cxp://subgraph/...`) and tool schemas (`cxp_get_context_subgraph`, `cxp_continue_subgraph`).
* **[`a2a/`](a2a/README.md)** — Google Agent-to-Agent (A2A) `AgentCard` capability extensions and `Task Artifact` wrappers (`application/vnd.cxp.subgraph+json`).

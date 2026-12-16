# Normative Wire Specification (`/spec`)

This directory contains the normative JSON Schema definitions and wire invariants for the **Context Exchange Protocol (CXP)**.

## Files
* **`cxp-v0.2-envelope.schema.json`** — JSON Schema (Draft 2020-12) defining the top-level `CxpEnvelope`, `SubGraph` container, `AnchorNode`, `GraphEntity`, `GraphRelationship`, `ProxyContinuationMarker`, and `GovernanceAttestation`.

* **`rfcs/`** — Proposed and accepted changes: [RFC 0001](rfcs/0001-request-context.md) (request context, 0.2.0) and [RFC 0002](rfcs/0002-profiles.md) (profiles bound to upstream schemas).

## Core Wire Rules (v0.2.0)
1. **Anchor-Centric 0-Hop Composition:** Tightly coupled properties inside an entity's `facets` map (such as column definitions inside a table contract or formulas inside a semantic metric) belong to the entity itself and consume **0 hops**.
2. **Hop-Bounded Traversal:** Traversal hops (`1..8`) are counted only when traversing edges in `subGraph.relationships` to distinct top-level entities.
3. **Edge Verification Semantics:** Every edge must declare a `verificationState` (`verifiedByLineage`, `unverifiedException`, `declaredDependency`, or `promised`) so agents can distinguish empirical pipeline telemetry from manual assertions.
4. **Lazy Continuation:** When traversal stops due to a hop budget or policy boundary, producers emit a `ProxyContinuationMarker` containing a `resolutionUri` rather than silently truncating the graph.
5. **Identity From the Transport:** Callers authenticate with the transport (MCP authorization, A2A security schemes). The envelope's `compiledFor` records who it was compiled for and never carries credentials.
6. **Question and Scope:** `question` says what is being asked; `scope` says which slice of the world (locations, time window, capabilities, organizations, regulatory regimes, quality floor) it covers. `perspective` is an open identifier with three well-known values.
7. **Honest Request Handling:** A provider never silently ignores a request hint. Each hint is reported in `requestHandling` as `applied`, `partially_applied`, `not_supported` or `overridden_by_policy`, and providers declare what they can act on in `sourceCapabilities.supportedRequestHints`.

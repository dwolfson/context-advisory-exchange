# Normative Wire Specification (`/spec`)

This directory contains the normative JSON Schema definitions and wire invariants for the **Context Exchange Protocol (CXP)**.

## Files
* **`cxp-v0.1-envelope.schema.json`** — JSON Schema (Draft 2020-12) defining the top-level `CxpEnvelope`, `SubGraph` container, `AnchorNode`, `GraphEntity`, `GraphRelationship`, `ProxyContinuationMarker`, and `GovernanceAttestation`.

## Core Wire Rules (v0.1.0)
1. **Anchor-Centric 0-Hop Composition:** Tightly coupled properties inside an entity's `facets` map (such as column definitions inside a table contract or formulas inside a semantic metric) belong to the entity itself and consume **0 hops**.
2. **Hop-Bounded Traversal:** Traversal hops (`1..8`) are counted only when traversing edges in `subGraph.relationships` to distinct top-level entities.
3. **Edge Verification Semantics:** Every edge must declare a `verificationState` (`verifiedByLineage`, `unverifiedException`, `declaredDependency`, or `promised`) so agents can distinguish empirical pipeline telemetry from manual assertions.
4. **Lazy Continuation:** When traversal stops due to a hop budget or policy boundary, producers emit a `ProxyContinuationMarker` containing a `resolutionUri` rather than silently truncating the graph.

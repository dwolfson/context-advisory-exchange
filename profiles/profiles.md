# CXP v0.1 Domain Profile Facets

Every `AnchorNode` and `GraphEntity` isolates domain-specific metadata inside its `facets` map using versioned keys:

| Facet Key | Standard Anchored | Purpose in Sub-Graph |
| :--- | :--- | :--- |
| `ossie.metric.v1` | Apache Ossie (Incubating) | Canonical metric formula, grain, dimensions, and `ai_context` instructions. |
| `odcs.contract.v3` | Bitol ODCS v3.2.0 | Schema fields, physical types, SLA freshness thresholds, and quality rules. |
| `openlineage.job.v2` | OpenLineage v2.0.2 | Job namespace, run state, completion timestamps, and transformation lineage. |
| `odrl.policy.v2` | W3C ODRL 2.2 | Classification tags, permitted roles, spatial boundaries, and AI usage prohibitions. |

# Domain Profile Facets (`/profiles`)

CXP avoids reinventing domain-specific metadata schemas by isolating external open standards inside the `facets` dictionary of `AnchorNode` and `GraphEntity` objects.

## Supported v0.1.0 Facet Keys

| Facet Key | Upstream Standard | Domain Role |
| :--- | :--- | :--- |
| **`ossie.metric.v1`** | [Apache Ossie (Incubating)](https://github.com/apache/ossie) | Canonical business metric formulas, aggregation grain, dimensions, and `ai_context` instructions. |
| **`odcs.contract.v3`** | [Bitol ODCS v3.2.0](https://github.com/bitol-io/open-data-contract-standard) | Physical schema types, nullability constraints, data quality checks, and freshness SLAs. |
| **`openlineage.job.v2`** | [OpenLineage v2.0.2](https://openlineage.io/) | Job namespace, run state, completion timestamps, and transformation lineage. |
| **`odrl.policy.v2`** | [W3C ODRL 2.2](https://www.w3.org/TR/odrl-model/) | Data classification tags, permitted roles, spatial boundaries, and AI model-training prohibitions. |
| **`accountability.v1`** | CXP Core Accountability | Human/team steward identity, contact handles, and responsibility domain bindings. |

## Adding New Profiles
Custom or industry-vertical profiles (such as clinical cohort rules or agent episodic memory traces) should use reverse-DNS or versioned namespace keys (e.g., `org.example.clinical.v1`) so intermediaries preserve them cleanly during round-trip serialization.

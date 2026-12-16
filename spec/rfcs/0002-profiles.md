# RFC 0002: Profiles bind facets to upstream schemas

* **Status:** Proposed (CXP 0.2.x; additive)
* **Depends on:** RFC 0001

## Problem

CXP's promise is that it reuses existing standards instead of inventing its own: metrics
in Apache Ossie, contracts in ODCS, lineage in OpenLineage, policy in ODRL. In 0.2.0 that
promise was only a naming convention. A facet called `ossie.metric.v1` could hold any JSON,
and the fixtures and demo used invented fields (`formula`, `grain`, `dimensions`) that are
not Ossie. Nothing checked them.

## Proposal

1. **A profile registry** (`profiles/registry.json`) lists every facet key with its
   upstream standard, upstream version (and commit, for unreleased versions), the schema
   file and the definition inside it, and a status:
   * `bound`: the facet MUST validate against that schema definition.
   * `named`: the key is reserved for that standard; contents are not yet validated.
2. **Vendored schemas.** Bound schemas are copied unmodified into `profiles/schemas/`,
   with attribution in NOTICE, so validation is reproducible offline and pinned to a
   version. Moving to a new upstream version is a new file plus a registry update.
3. **`ossie.metric.v1` is bound** to Ossie 0.3.0.dev0 `#/$defs/Metric`. The facet is exactly
   one Ossie Metric object. Data Ossie has no field for goes in Ossie's own
   `nonportable_extensions`, not in new top-level keys.
4. **Conformance CT-13** validates every bound facet in an envelope. Negative fixture:
   `invalid/invalid_profile_facet_ossie.json`.

```json
"facets": {
  "ossie.metric.v1": {
    "name": "net_revenue",
    "display_name": "Net Revenue",
    "expression": { "sql": "SUM(gross_sales) - SUM(returns) - SUM(discounts)" },
    "datatype": "Decimal",
    "ai_context": { "instructions": "Use for reported revenue. Figures before 2026-10-15 were restated." },
    "nonportable_extensions": [
      { "vendor_name": "WOLFPACK", "data": { "grain": "day", "restatement": { "effective": "2026-07-01" } } }
    ]
  }
}
```

## Why keep the key `ossie.metric.v1`

The `v1` is the version of the CXP profile, not of Ossie. The registry records which Ossie
version profile v1 carries. If Ossie makes a breaking change, CXP publishes
`ossie.metric.v2` bound to the new schema, and providers can send both during a migration.

## Not in this RFC

* Binding ODCS, OpenLineage and ODRL. ODCS and OpenLineage publish JSON Schemas and can be
  bound the same way; ODRL is JSON-LD and may need a SHACL check instead.
* Whether a facet may carry a whole Ossie semantic model rather than one metric.
* Advertising profile versions in the capability document (RFC 0003).

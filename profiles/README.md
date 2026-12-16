# Domain profiles (`/profiles`)

CXP does not define its own metric, contract, lineage or policy formats. Each entity's
`facets` map carries objects from existing open standards, under a key that says which
standard and which version. `registry.json` binds every key to its upstream schema.

```mermaid
flowchart LR
    E["Entity in a CXP sub-graph"] --> F["facets"]
    F --> O["ossie.metric.v1<br/>= one Apache Ossie Metric"]
    F --> C["odcs.contract.v3<br/>= ODCS contract fragment"]
    F --> L["openlineage.job.v2<br/>= OpenLineage job facet"]
    F --> P["odrl.policy.v2<br/>= ODRL policy"]
    O -. "validated by CT-13 against" .-> OS[("schemas/ossie/<br/>ossie-schema-0.3.0.dev0.json")]
```

## Profiles

| Facet key | Upstream standard | Carries | Status |
| :--- | :--- | :--- | :--- |
| `ossie.metric.v1` | [Apache Ossie (Incubating)](https://ossie.apache.org/) 0.3.0.dev0 | One Ossie `Metric` object: `name`, `expression` (`sql` or `nonportable_dialects`), optional `display_name`, `description`, `datatype`, `ai_context`, `extended_metadata`, `nonportable_extensions` | **Bound**: validated by CT-13 |
| `odcs.contract.v3` | [Bitol ODCS](https://github.com/bitol-io/open-data-contract-standard) v3 | Schema, quality and SLA fragment of a data contract | Named; not yet validated |
| `openlineage.job.v2` | [OpenLineage](https://openlineage.io/) | Job identity and latest run state | Named; not yet validated |
| `odrl.policy.v2` | [W3C ODRL 2.2](https://www.w3.org/TR/odrl-model/) | Permissions, prohibitions and constraints | Named; not yet validated |

**Bound** means the facet must validate against the pinned upstream schema, and the
conformance suite rejects an envelope whose facet does not. **Named** means the key is
reserved for that standard, but the contents are not yet checked. Binding the remaining
three is a good first contribution.

## Data the standard has no field for

Put it where the standard says vendor data goes. For Ossie that is
`nonportable_extensions`: for example, the demo keeps a metric's grain, dimensions and
restatement note there under `vendor_name: "WOLFPACK"`.

## Adding a profile

Use a reverse-DNS or `standard.object.vN` key (for example `org.example.clinical.v1`),
add an entry to `registry.json` and, if the standard publishes a JSON Schema, vendor it
under `schemas/` and mark the entry `bound`. See [RFC 0002](../spec/rfcs/0002-profiles.md).

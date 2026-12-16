# RFC 0003: The capability document and the CXP vocabulary

* **Status:** Proposed (CXP 0.2.x; additive)
* **Depends on:** RFC 0001, RFC 0002

## Problem

RFC 0001 said a consumer learns what a provider can do from its *capability document*,
but 0.2.0 never defined that document. Two questions had no answer in the spec:

1. **Where does the document come from?** The demo built it in the consumer's own
   process. Nothing said who publishes it or where a consumer reads it.
2. **How does a consumer interpret its lists?** `supportedRequestHints`,
   `supportedPerspectives`, `supportedDomains` and `temporalCompleteness` were lists of
   strings with no dictionary. A consumer could not tell `scope.locations` (a CXP term)
   from `scope.region` (a typo or a private extension), or know what `as_of_content_only`
   means for its request.

## Proposal

### 1. The provider publishes the document

A CXP provider is responsible for publishing exactly one capability document that
describes what it can do. It publishes it on every binding it supports:

| Binding | Where the document is |
| :--- | :--- |
| MCP | The resource `cxp://capabilities` (`application/json`) on the provider's MCP server. |
| A2A | The `params` of the CXP extension in the Agent Card's `capabilities.extensions`, with `uri` `https://specs.odpi.org/cxp/v0.2/a2a-extension`. |
| Registries | A registry entry MAY carry a copy. The copy served by the provider wins. |

A consumer SHOULD read the document over the same connection it will call tools on, so
the document and the answers come from the same, authenticated party.

### 2. The document has a schema

[`spec/cxp-v0.2-capabilities.schema.json`](../cxp-v0.2-capabilities.schema.json) defines it:

| Field | Required | What it tells the consumer |
| :--- | :---: | :--- |
| `specVersion`, `vocabulary` | yes, no | Which CXP version and which vocabulary the names come from. |
| `provider` | yes | Id, name and description. |
| `endpoint` | yes | Base URI. Continuation markers from this provider start with `endpoint + "/"`. |
| `authority.idPrefixes` | yes | Entity ids this provider owns. Consumers route anchors with it. |
| `supportedPerspectives` | yes | Well-known or provider-defined perspectives. |
| `supportedRequestHints` | yes | Request hints the provider can act on. A hint not listed will be reported `not_supported`. |
| `supportedDomains` | yes | Which of the five domains it holds. |
| `temporalCompleteness` | yes | How far back it can answer. |
| `supportedProfiles` | no | Facet keys it can emit (from the profile registry, RFC 0002). |
| `supportedDisclosureModes`, `sourceTier`, `maxHopsLimit`, `mimeType` | no | Limits and modes. |

Unknown top-level fields are not allowed, except ones starting `x_`.

### 3. Every name is in the vocabulary

[`spec/cxp-v0.2-vocabulary.json`](../cxp-v0.2-vocabulary.json), rendered as
[`spec/VOCABULARY.md`](../VOCABULARY.md), is the dictionary. For each request hint it
gives where the hint is echoed in the envelope, what it means, and what `applied` and
`partially_applied` mean *for that hint*. It also defines hint outcomes, the well-known
perspectives, domains, temporal completeness values, source tiers and disclosure modes,
and points to [`profiles/registry.json`](../../profiles/registry.json) for profile keys.

**Extension rule.** A name that the vocabulary does not define MUST start with `x_`
(a scope key: `scope.x_`; a profile key: `x_`). A consumer MUST NOT assume anything about
an `x_` name it does not recognise. Perspectives stay open (RFC 0001): a provider-defined
perspective is a URI or reverse-DNS name.

The same rule applies to the keys of an envelope's `requestHandling` and to
`sourceCapabilities.supportedRequestHints`.

```mermaid
flowchart LR
    P["Provider"] -- "publishes" --> D["Capability document<br/>cxp://capabilities<br/>or A2A extension params"]
    D --> S["Schema<br/>cxp-v0.2-capabilities.schema.json"]
    D --> V["Vocabulary<br/>cxp-v0.2-vocabulary.json"]
    D --> R["Profile registry<br/>profiles/registry.json"]
    S & V & R --> C["Consumer"]
    C -- "routes by authority,<br/>sends only hints it understands" --> P
    P -- "envelope + requestHandling<br/>(same names)" --> C
```

### 4. Conformance CT-14

The conformance runner checks capability documents (`--capabilities FILE`, and the
fixtures in `conformance/fixtures/capabilities/`):

* the document matches the schema;
* every `supportedRequestHints` entry is in the vocabulary or is an `x_` extension;
* every `supportedProfiles` entry is in the profile registry or starts with `x_`.

For envelopes it also checks that every `requestHandling` key and every
`sourceCapabilities.supportedRequestHints` entry follows the extension rule.

Negative fixtures: unknown hint name (`scope.region`), unregistered profile, missing
`authority`, and an undefined `temporalCompleteness` term.

### 5. Reference implementation

* `cxp_reference.mcp_server.capability_document()` produces a conforming document, and
  the MCP server serves it at `cxp://capabilities`.
* `cxp_reference.discovery` reads `cxp://capabilities` from each MCP session, checks it
  against the schema, explains its hints through the vocabulary, and builds a
  `Directory` whose handles are MCP sessions.
* Demo scene 5 now runs entirely over MCP: discover, explain, route, call.
* `bindings/a2a/a2a-agent-card.json` carries the document as extension `params`, and a
  test checks it.

## Example

```json
{
  "specVersion": "0.2.0",
  "vocabulary": "https://specs.odpi.org/cxp/v0.2/vocabulary",
  "provider": { "id": "lineage", "name": "Wolfpack Data Platform (lineage & policy)" },
  "endpoint": "cxp://lineage.wolfpack.example",
  "authority": { "idPrefixes": ["urn:wolfpack:lin:"] },
  "supportedPerspectives": ["BusinessConsumer", "TechnicalBuilder", "GovernanceAuditor"],
  "supportedRequestHints": ["perspective", "maxHops", "scope.locations", "scope.regulatoryRegimes",
                            "disclosureMode", "budgetCeilingTokens"],
  "supportedProfiles": ["odcs.contract.v3", "openlineage.job.v2", "odrl.policy.v2"],
  "supportedDomains": ["TechnicalAsset", "ProvenanceLineage", "GovernancePolicy"],
  "temporalCompleteness": "current_only",
  "sourceTier": "Tier2_Catalog",
  "maxHopsLimit": 8
}
```

A consumer reading this knows, before it sends anything, that `asOfTime` will be
reported `not_supported` (it is not listed, and `current_only` means "knows only the
present"), and that facets will carry ODCS, OpenLineage and ODRL content.

## Compatibility

Additive. Envelopes are unchanged. Providers that used hint names outside the
vocabulary must rename them with an `x_` prefix. The reference providers and all fixtures
already conform.

## Open questions

* Should the vocabulary move to its own versioned URL so it can grow between spec
  releases? For now it is versioned with the spec.
* Should a capability document be signed, like `attestation` on envelopes?
* A well-known HTTPS location (for example `/.well-known/cxp`) for providers that are
  neither MCP servers nor A2A agents.

<!-- Generated from cxp-v0.2-vocabulary.json by spec/tools/render_vocabulary.py. Do not edit by hand. -->

# CXP 0.2.0 vocabulary

Every name that a capability document or an envelope may use, and what it means. A consumer reads a provider's capability document through this dictionary. Vocabulary id: `https://specs.odpi.org/cxp/v0.2/vocabulary`.

**Extensions.** A name that is not defined here MUST start with x_ (for a scope key: scope.x_). Consumers MUST NOT assume anything about an x_ name they do not recognise.

## Request hints

Names in `supportedRequestHints` and keys of `requestHandling`. *Echoed at* is the envelope field that records what was asked; The last columns say what each status means for this hint; a blank cell means the general meaning under [Hint outcomes](#hint-outcomes).

| Hint | Echoed at | Meaning | `applied` means | `partially_applied` means |
| --- | --- | --- | --- | --- |
| `perspective` | `perspective` | Which view of the graph the caller wants (see perspectives). | Entities, relationships and facets were selected and shaped for the requested perspective. | The provider mapped the requested perspective to a related one it knows; the note says which. |
| `question` | `question` | The question the context is for: a registered question ref, free text, an intent, or a mix. | The provider used the question to rank or select what it returned. | Only some parts of the question were used (for example focusEntities but not text). |
| `question.focusEntities` | `question.focusEntities` | Entities the caller cares most about; they should survive a tight budget. | Focus entities were ranked first and kept when the budget forced cuts. | Some focus entities were outside the walk and could not be kept. |
| `scope` | `scope` | Shorthand for every scope.* key. A provider that lists scope supports all defined scope keys. | Every scope key in the request was honoured. |  |
| `scope.locations` | `scope.locations` | Jurisdictions, regions or sites, such as ISO 3166 codes (EU, US-CA). | Only items relevant to those locations were returned. |  |
| `scope.timeWindow` | `scope.timeWindow` | The business period the question is about. Not the same as asOfTime, which is when the knowledge is read. | Items outside the window were left out. |  |
| `scope.businessCapabilities` | `scope.businessCapabilities` | Business capabilities or processes the question concerns. | Selection was limited to those capabilities. |  |
| `scope.organizations` | `scope.organizations` | Organizational units the question concerns. | Selection was limited to items owned by or serving those organizations. |  |
| `scope.regulatoryRegimes` | `scope.regulatoryRegimes` | Regulatory regimes in play, such as GDPR, HIPAA or SOX. | Policies and obligations for those regimes were included and others left out. |  |
| `scope.qualityFloor` | `scope.qualityFloor` | The lowest quality or certification level the caller will accept. | Items below the floor were left out and listed in the honesty manifest. |  |
| `maxHops` | `constraints.maxHops` | How far to walk from the anchor. The provider's limit is maxHopsLimit in its capability document. | The walk stopped at maxHops and continuation markers show where it stopped. | The provider capped the walk below the request; the note says at what depth. |
| `asOfTime` | `asOfTime` | Answer as the graph stood at this time. What is possible depends on temporalCompleteness. | Content and relationships are as they were at asOfTime. | Content is historical but relationships are current (as_of_content_only). |
| `budgetCeilingTokens` | `constraints.budgetCeilingTokens` | The most tokens the caller can spend on the payload. The unit is tokens as estimated by the provider. | The payload was trimmed to fit and dropped items are listed with reason dropped_by_budget. |  |
| `disclosureMode` | `constraints.disclosureMode` | How the honesty manifest describes items the caller may not see (see disclosureModes). | Excluded items are described in the requested mode. |  |

## Hint outcomes

Values of `requestHandling.<hint>.status`.

| Name | Meaning |
| --- | --- |
| `applied` | The provider did what the hint asked. |
| `partially_applied` | The provider did part of it; the note says what. |
| `not_supported` | The provider cannot act on this hint. The result is as if it had not been sent. |
| `overridden_by_policy` | The provider could act on it, but policy for this caller required something else. |

## Perspectives

Well-known values of `perspective` and `supportedPerspectives`.

| Name | Meaning |
| --- | --- |
| `BusinessConsumer` | Meaning, ownership and trustworthiness: definitions, stewards, quality, caveats. Little physical detail. |
| `TechnicalBuilder` | How it is built: tables, jobs, lineage, expressions, schemas. |
| `GovernanceAuditor` | Policy, obligations, access decisions and evidence, including what was withheld and why. |
| *(others)* | Providers may define more. A provider-defined perspective SHOULD be a URI or reverse-DNS name. A provider that receives a perspective it does not know SHOULD answer for one it does know, report perspective as not_supported, and name the fallback in the note. |

## Domains

Values of `supportedDomains` and of `domain` on entities.

| Name | Meaning |
| --- | --- |
| `TechnicalAsset` | Physical things: datasets, tables, columns, files, APIs, models. |
| `SemanticMetric` | Business meaning: metrics, terms, definitions. |
| `ProvenanceLineage` | How data moves: jobs, runs, transformations. |
| `GovernancePolicy` | Rules: policies, contracts, classifications, obligations. |
| `AccountabilitySteward` | People and teams responsible: owners, stewards, approvers. |

## Temporal completeness

Values of `temporalCompleteness`: how far back a provider can answer.

| Name | Meaning |
| --- | --- |
| `bi_temporal` | Can answer as of any past time, for content and relationships. |
| `as_of_content_only` | Keeps history of content (definitions, facets) but relationships are current. |
| `current_only` | Knows only the present. asOfTime will be reported not_supported. |

## Source tiers

Values of `sourceTier`.

| Name | Meaning |
| --- | --- |
| `Tier1_File` | Serves context from files or a simple store. Easy to run; limited history and scale. |
| `Tier2_Catalog` | Fronts an existing data catalog or semantic layer. |
| `Tier3_NormalizedHub` | Serves from a normalized metadata hub that federates many sources. |

## Disclosure modes

Values of `disclosureMode` and `supportedDisclosureModes`.

| Name | Meaning |
| --- | --- |
| `verbose` | Name each excluded item and the reason. |
| `count_only` | Say how many items were excluded, but not which. |
| `opaque_filtered` | Say only that something was filtered. |

## Profiles

Facet keys (such as ossie.metric.v1) and the upstream standard each one carries. A profile in supportedProfiles MUST be in the registry or start with x_. The list is [profiles/registry.json](../profiles/registry.json).

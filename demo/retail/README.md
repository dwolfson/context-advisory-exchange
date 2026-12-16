# Wolfpack Outfitters: a CXP demo

Wolfpack Outfitters is a made-up outdoor-gear retailer selling in the US and the EU. Its
context lives with two providers that do not share a database:

| Provider | Holds | Can answer as of a past date? |
| :--- | :--- | :--- |
| **Metrics & Glossary** (`providers/semantic`) | Metric definitions with their published versions, stewards | Yes |
| **Data Platform** (`providers/lineage`) | Datasets, pipeline jobs, usage policies | No, current state only |

Four people call them (`principals.json`): Ana (US finance analyst), Marta (EU finance
analyst, cleared for EU personal data), Devon (data engineer) and Priya (privacy officer).
One usage policy (`policies.json`) guards EU personal data. In Q3, Finance restated Net
Revenue to exclude gift-card breakage.

## The five scenes

| Scene | Question it answers | Shown by |
| :--- | :--- | :--- |
| 1. Grounding plus policy | Does the agent get the current definition, its owner, and no physical details it should not see? | Net Revenue v2 with its restatement note; connection strings removed for business readers |
| 2. Different callers, honest exclusions | Do two people asking the same thing get what each may see, and are they told what was left out? | Ana and Marta on EU orders; verbose, count-only and opaque disclosure; a protected anchor answers exactly like a missing one |
| 3. As-of replay and caching | Can we reproduce what an agent was told before the restatement? Is caching safe? | Net Revenue as of 30 Sep (v1) and now (v2); a repeat request is a cache hit; callers with different rights never share a cache entry; the current-only provider says it cannot replay |
| 4. Federation | Can context spread across providers be assembled? | Net Revenue (semantic) followed across a continuation marker into its pipeline and source tables (lineage) |
| 5. Discovery and fallback | How does a consumer find the right provider, and what happens when a provider cannot honour part of a request? | Routing by each provider's capability document; an unknown perspective, a question and an unsupported scope key reported in `requestHandling` |

See [the demo guide](../README.md) for a walk through each proof of concept. Run the walkthrough with `python3 demo/retail/run_demo.py`. The same scenes are tests in
`reference/python/tests/test_scenes.py`, and every envelope they produce must pass the
schema and the conformance invariants.

## Files

* `federation.json`: which provider is authoritative for which identifiers, and its endpoint.
* `principals.json`: the callers. In a real deployment these come from transport authentication.
* `policies.json`: the shared, machine-checkable form of the usage policy.
* `providers/<id>/provider.json`: the provider's capability declaration.
* `providers/<id>/entities.json`, `relationships.json`: its data.

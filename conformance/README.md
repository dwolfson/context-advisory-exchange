# CXP Conformance Test Suite (`CT-01` – `CT-17`)

Validates CXP v0.2 producers, consumers, and federation hubs against the normative Draft 2020-12 schema and behavioral invariants.

## Conformance Levels
- **Level 1 (Core Producer/Consumer):** `CT-01` through `CT-08`, plus `CT-10`, `CT-11` (honest request handling), `CT-12` (identity without credentials) `CT-13` (profile facets match their upstream schema, see `profiles/registry.json`) and `CT-14` (capability documents match `spec/cxp-v0.2-capabilities.schema.json`, and every request hint, profile and term is defined in the CXP vocabulary or starts with `x_`), `CT-15` (a fingerprint matches the content it covers), `CT-16` (a budget reported as applied is met in its unit, and exact usage can be re-measured) and `CT-17` (every `sameAs` link says who asserted it and how, and every overlap is resolved to a real candidate or left out as a conflict; RFC 0005). Achievable by lightweight Tier 1 YAML/dbt adapters.
- **Level 2 (Temporal & Sovereign):** Adds `CT-09` (bi-temporal `asOf` replay & forward-only recall) and Profile 2 (`IDSA DSP` / `W3C DID-VC`).

## Running the Harness
```bash
python3 conformance/cli/cxp_conform.py --level 2
python3 conformance/cli/cxp_conform.py --file path/to/your_envelope.json
python3 conformance/cli/cxp_conform.py --capabilities path/to/your_capability_document.json
```

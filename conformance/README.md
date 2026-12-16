# CXP Conformance Test Suite (`CT-01` – `CT-13`)

Validates CXP v0.2 producers, consumers, and federation hubs against the normative Draft 2020-12 schema and behavioral invariants.

## Conformance Levels
- **Level 1 (Core Producer/Consumer):** `CT-01` through `CT-08`, plus `CT-10`, `CT-11` (honest request handling), `CT-12` (identity without credentials) and `CT-13` (profile facets match their upstream schema, see `profiles/registry.json`). Achievable by lightweight Tier 1 YAML/dbt adapters.
- **Level 2 (Temporal & Sovereign):** Adds `CT-09` (bi-temporal `asOf` replay & forward-only recall) and Profile 2 (`IDSA DSP` / `W3C DID-VC`).

## Running the Harness
```bash
python3 conformance/cli/cxp_conform.py --level 2
python3 conformance/cli/cxp_conform.py --file path/to/your_envelope.json
```

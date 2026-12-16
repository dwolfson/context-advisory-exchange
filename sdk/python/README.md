# CXP Python SDK (`sdk/python`)

Zero-dependency Pydantic v2 models, envelope validators, and perspective-based redaction helpers for CXP v0.2.0.

## Installation
From the repository root, with [uv](https://docs.astral.sh/uv/):
```bash
uv sync                          # installs cxp-sdk (editable) and the dev tools into .venv
```
Or with pip: `pip install -e sdk/python`.

## Tests
```bash
uv run pytest sdk/python/tests   # every valid conformance fixture must parse and round-trip
```

## Usage
```python
import json
from cxp_sdk import CxpEnvelope, apply_perspective_filter

with open("../../examples/metric_trust_arr_audit.json") as f:
    env = CxpEnvelope.model_validate(json.load(f))

safe_env = apply_perspective_filter(env)
print(safe_env.subGraph.rootAnchor.name)
```

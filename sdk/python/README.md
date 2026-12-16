# CXP Python SDK (`sdk/python`)

Zero-dependency Pydantic v2 models, envelope validators, and perspective-based redaction helpers for CXP v0.1.0.

## Installation (Local Editable)
```bash
pip install pydantic
export PYTHONPATH=$PWD
```

## Tests
```bash
pip install pydantic pytest
python3 -m pytest -q tests   # every valid conformance fixture must parse and round-trip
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

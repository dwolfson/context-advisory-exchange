# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Exchange Protocol project.
"""The Python SDK must accept every valid conformance fixture and example,
and must round-trip them without losing fields."""
import json
from datetime import datetime
from pathlib import Path

import pytest

from cxp_sdk import CxpEnvelope

REPO = Path(__file__).resolve().parents[3]
VALID = sorted((REPO / "conformance" / "fixtures" / "valid").glob("*.json"))
EXAMPLES = sorted((REPO / "examples").glob("*.json"))


def _strip_none(obj):
    if isinstance(obj, dict):
        return {k: _strip_none(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        return [_strip_none(v) for v in obj]
    return obj


@pytest.mark.parametrize("path", VALID + EXAMPLES, ids=lambda p: p.name)
def test_valid_envelopes_parse_and_round_trip(path):
    raw = json.loads(path.read_text())
    env = CxpEnvelope.model_validate(raw)
    dumped = json.loads(env.model_dump_json(exclude_none=True))
    # Timestamps may be re-serialized (e.g. Z vs +00:00); compare parsed values instead.
    for key in ("timestamp", "asOfTime", "hubAsOf"):
        if key in raw:
            assert datetime.fromisoformat(dumped.pop(key)) == datetime.fromisoformat(
                raw.pop(key).replace("Z", "+00:00")
            )
    assert dumped == _strip_none(raw)


def test_fixtures_found():
    assert len(VALID) >= 7


SCHEMA_INVALID = ["invalid_hop_overflow.json", "invalid_verification_state.json"]


@pytest.mark.parametrize("name", SCHEMA_INVALID)
def test_schema_invalid_fixtures_are_rejected(name):
    from pydantic import ValidationError

    raw = json.loads((REPO / "conformance" / "fixtures" / "invalid" / name).read_text())
    with pytest.raises(ValidationError):
        CxpEnvelope.model_validate(raw)

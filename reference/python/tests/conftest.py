# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Exchange Protocol project.
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / "reference" / "python"), str(REPO / "sdk" / "python"), str(REPO / "conformance" / "cli")]

FIXED_NOW = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def providers():
    from cxp_reference.demo import load_providers

    return load_providers(clock=lambda: FIXED_NOW)


@pytest.fixture
def who():
    from cxp_reference.demo import caller

    return caller


@pytest.fixture
def conformant():
    """Assert an envelope passes the schema and every conformance invariant."""
    import json

    import jsonschema
    from cxp_conform import check_invariants, check_profiles, load_profile_validators, load_vocabulary

    schema = json.loads((REPO / "spec" / "cxp-v0.2-envelope.schema.json").read_text())
    validator = jsonschema.Draft202012Validator(schema)
    profiles = load_profile_validators(REPO)
    load_vocabulary(REPO)

    def check(env):
        errors = [e.message for e in validator.iter_errors(env)] + check_invariants(env) + check_profiles(env, profiles)
        assert not errors, errors
        return env

    return check

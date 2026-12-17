# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange project.
"""The live conformance harness (conformance/live): the reference provider passes, and a
provider with a known fault fails the check written for that fault."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
LIVE = REPO / "conformance" / "live"
sys.path[:0] = [str(LIVE)]

pytest.importorskip("mcp.server.mcpserver")


def run(tmp_path, faults=()):
    from cax_live import run_target

    cfg = json.loads((LIVE / "targets" / "reference-inprocess.json").read_text())
    cfg["connect"]["inprocess"]["kwargs"]["faults"] = list(faults)
    path = tmp_path / "target.json"
    path.write_text(json.dumps(cfg))
    return {r.id: r for r in run_target(path)}


def test_reference_provider_passes_every_live_check(tmp_path):
    results = run(tmp_path)
    assert {r.id: r.status for r in results.values()} == {f"LV-{i:02d}": "PASS" for i in range(1, 13)}, \
        {r.id: r.details for r in results.values() if r.status != "PASS"}


@pytest.mark.parametrize("fault, check", [
    ("shared_cache", "LV-08"),
    ("leaky_errors", "LV-05"),
    ("no_fail_closed", "LV-04"),
])
def test_harness_catches_a_faulty_provider(tmp_path, fault, check):
    results = run(tmp_path, [fault])
    assert results[check].status == "FAIL", results[check]

# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange project.
"""An in-process target for the live harness: a reference provider from the Wolfpack demo,
served over MCP by cax_reference.mcp_server.build_server.

In-process, one server answers every persona, so the harness can test that answers are never
shared between callers. The harness picks the persona before each call with select().

Faults (for testing the harness itself; never used against a real provider):

* shared_cache   - the cache key ignores who is calling, so one caller can get another's answer;
* leaky_errors   - an anchor the caller may not see fails with a different error from an unknown one;
* no_fail_closed - an unknown policy is treated as allow.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, Iterable, Tuple

from cax_reference.demo import load_callers, load_providers
from cax_reference.mcp_server import build_server
from cax_reference.policy import RolePolicy
from cax_reference.provider import NotFound, Provider

# An entity governed by a policy no one has defined. A provider must refuse it to everyone.
UNKNOWN_POLICY_PROBE = {
    "id": "urn:wolfpack:sem:metric:x_unknown_policy_probe",
    "type": "Metric",
    "domain": "SemanticMetric",
    "name": "Probe: governed by an undefined policy",
    "policies": ["urn:wolfpack:lin:policy:x_not_defined"],
    "facets": {},
}


class _SharedCacheProvider(Provider):
    def _cache_key(self, req, caller):  # noqa: D401 - deliberately wrong
        return super()._cache_key(req, type(caller)(principal="anyone"))


class _LeakyProvider(Provider):
    def get_subgraph(self, req, caller):
        root = self.store.entity(req.anchorId)
        if root is not None and not self.policy.decide(root, caller).allowed:
            raise PermissionError(f"Access to {req.anchorId} is denied by policy")
        return super().get_subgraph(req, caller)


class _AllowUnknownPolicy(RolePolicy):
    def decide(self, entity, caller):
        known = [p for p in entity.policies if p in self.policies]
        return super().decide(replace(entity, policies=known), caller)


def serve(provider: str = "semantic", faults: Iterable[str] = ()) -> Tuple[Any, Any]:
    """Return (MCP server, select). select(principal) sets who the next call comes from."""
    faults = set(faults)
    base = load_providers()[provider]
    cls = Provider
    if "shared_cache" in faults:
        cls = _SharedCacheProvider
    if "leaky_errors" in faults:
        cls = _LeakyProvider
    policy = base.policy
    if "no_fail_closed" in faults:
        policy = _AllowUnknownPolicy(base.policy.policies)
    p = cls(base.store, policy, base.federation)
    p.store._entities.setdefault(UNKNOWN_POLICY_PROBE["id"], UNKNOWN_POLICY_PROBE)

    callers = load_callers()
    current: Dict[str, str] = {}

    def identify():
        return callers[current["principal"]]

    def select(principal: str) -> None:
        if principal not in callers:
            raise KeyError(f"unknown principal {principal}")
        current["principal"] = principal

    return build_server(p, callers, identify=identify), select


__all__ = ["serve", "NotFound", "UNKNOWN_POLICY_PROBE"]

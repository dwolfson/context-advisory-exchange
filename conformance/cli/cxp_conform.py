#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


try:
    import rfc8785
    HAS_JCS = True
except ImportError:
    HAS_JCS = False

import hashlib
import math

SPEC_VERSION = "0.2.0"


def _jcs_size(obj, unit: str) -> int:
    text = rfc8785.dumps(obj)
    if unit == "bytes":
        return len(text)
    chars = len(text.decode("utf-8"))
    return chars if unit == "characters" else max(1, math.ceil(chars / 4))


def check_fingerprint(envelope: dict) -> list[str]:
    """CT-15: a fingerprint, when present, is SHA-256 over the JCS form of what it covers."""
    fp = envelope.get("fingerprint")
    if fp is None or not HAS_JCS:
        return []
    material = {k: envelope[k] for k in fp.get("covers", ["subGraph", "manifest"]) if k in envelope}
    expected = hashlib.sha256(rfc8785.dumps(material)).hexdigest()
    if fp.get("value") != expected:
        return [f"CT-15: fingerprint {str(fp.get('value'))[:12]}... does not match the content it covers (expected {expected[:12]}...)"]
    return []


def check_budget(envelope: dict) -> list[str]:
    """CT-16: a budget reported as applied is met, in the unit asked for, and exact
    measurements in characters or bytes can be re-checked."""
    errors = []
    budget = envelope.get("constraints", {}).get("budget")
    used = envelope.get("manifest", {}).get("budgetUsed")
    status = envelope.get("requestHandling", {}).get("budget", {}).get("status")
    if budget is None:
        return errors
    if status in ("applied", "partially_applied") and used is None:
        errors.append("CT-16: budget was applied but manifest.budgetUsed is missing")
        return errors
    if used is None:
        return errors
    if used.get("unit") != budget.get("unit"):
        errors.append(f"CT-16: budget asked in {budget.get('unit')} but usage reported in {used.get('unit')}")
    if status == "applied" and used.get("amount", 0) > budget.get("ceiling", 0):
        errors.append(f"CT-16: budget reported applied but {used.get('amount')} {used.get('unit')} exceeds the ceiling of {budget.get('ceiling')}")
    if HAS_JCS and used.get("method") == "exact" and used.get("unit") in ("characters", "bytes") and "subGraph" in envelope:
        actual = _jcs_size(envelope["subGraph"], used["unit"])
        if actual != used.get("amount"):
            errors.append(f"CT-16: budgetUsed says {used.get('amount')} {used['unit']} but the subGraph measures {actual}")
    return errors


def _covered(key: str, handling: dict) -> bool:
    """A hint is reported if it, or its parent hint (scope for scope.locations), has an entry."""
    return key in handling or (("." in key) and key.split(".", 1)[0] in handling)


def check_request_handling(envelope: dict) -> list[str]:
    """CT-11: honest request handling. Hints echoed in the envelope must each be reported,
    and a provider must not claim to have applied a hint it does not declare support for."""
    errors = []
    handling = envelope.get("requestHandling", {})

    hints = []
    if "question" in envelope:
        hints.append("question")
    for key in envelope.get("scope", {}):
        hints.append(f"scope.{key}")
    for key in hints:
        if not _covered(key, handling):
            errors.append(f"CT-11: Request hint '{key}' is echoed but missing from requestHandling (silent drop)")

    supported = envelope.get("sourceCapabilities", {}).get("supportedRequestHints")
    if supported is not None:
        for key, outcome in handling.items():
            if outcome.get("status") in ("applied", "partially_applied") and not _covered(key, dict.fromkeys(supported)):
                errors.append(f"CT-11: requestHandling claims '{key}' was {outcome['status']} but sourceCapabilities.supportedRequestHints does not list it")
    return errors


def load_profile_validators(repo_root: Path) -> dict:
    """CT-13: one validator per facet key that the profile registry binds to a schema."""
    if not HAS_JSONSCHEMA:
        return {}
    registry = json.loads((repo_root / "profiles" / "registry.json").read_text())
    validators = {}
    for entry in registry["profiles"]:
        if entry.get("status") != "bound":
            continue
        doc = json.loads((repo_root / "profiles" / entry["schema"]).read_text())
        if entry["definition"] in ("#", ""):
            target = doc  # the facet is a whole upstream document
        else:
            target = {"$schema": doc.get("$schema"), "$defs": doc.get("$defs", {}), "$ref": entry["definition"]}
        cls = jsonschema.validators.validator_for(target, default=jsonschema.Draft202012Validator)
        validators[entry["key"]] = cls(target, format_checker=cls.FORMAT_CHECKER)
    return validators


def load_vendor_validators(repo_root: Path, extra_registries=()) -> dict:
    """CT-13: one validator per (profile, vendor) that registered a schema for its extension data.
    Registrations come from profiles/registry.json and from any --vendor-registry files; a schema
    path is relative to the file that registers it."""
    if not HAS_JSONSCHEMA:
        return {}
    validators = {}
    for reg_path in [repo_root / "profiles" / "registry.json", *map(Path, extra_registries)]:
        reg = json.loads(reg_path.read_text())
        for entry in reg.get("vendorExtensions", []):
            schema = json.loads((reg_path.parent / entry["schema"]).read_text())
            validators[(entry["profile"], entry["vendor_name"])] = jsonschema.Draft202012Validator(schema)
    return validators


def load_extension_points(repo_root: Path) -> dict:
    registry = json.loads((repo_root / "profiles" / "registry.json").read_text())
    return {e["key"]: e["extensionPoint"] for e in registry["profiles"] if "extensionPoint" in e}


EXTENSION_POINTS: dict = {}
VENDOR_VALIDATORS: dict = {}


def check_profiles(envelope: dict, validators: dict, vendor_validators: dict | None = None) -> list[str]:
    vendor_validators = VENDOR_VALIDATORS if vendor_validators is None else vendor_validators
    errors = []
    sub = envelope.get("subGraph", {})
    for node in [sub.get("rootAnchor", {}), *sub.get("entities", [])]:
        for key, facet in node.get("facets", {}).items():
            v = validators.get(key)
            if v is None:
                continue
            for err in v.iter_errors(facet):
                where = "/".join(str(p) for p in err.path) or "(facet)"
                errors.append(f"CT-13: facet '{key}' on '{node.get('id')}' does not match its profile schema: {err.message} at {where}")
            errors.extend(check_vendor_data(key, facet, node.get("id"), vendor_validators))
    return errors


def check_vendor_data(key: str, facet: dict, node_id, vendor_validators: dict) -> list[str]:
    """CT-13: vendor data in a profile's extension point matches the vendor's registered schema."""
    point = EXTENSION_POINTS.get(key)
    if not point or not isinstance(facet, dict):
        return []
    errors = []
    for ext in facet.get(point["array"], []) or []:
        vendor = ext.get(point["vendorKey"]) if isinstance(ext, dict) else None
        v = vendor_validators.get((key, vendor))
        if v is None:
            continue
        for err in v.iter_errors(ext.get(point["dataKey"])):
            where = "/".join(str(p) for p in err.path) or "(data)"
            errors.append(f"CT-13: {vendor} extension data in '{key}' on '{node_id}' does not match the vendor's registered schema: {err.message} at {where}")
    return errors


VOCABULARY: dict = {}
REGISTERED_PROFILES: set = set()


def load_vocabulary(repo_root: Path) -> None:
    """CT-14: the names a capability document or envelope may use (spec/cxp-v0.2-vocabulary.json)."""
    VOCABULARY.update(json.loads((repo_root / "spec" / "cxp-v0.2-vocabulary.json").read_text()))
    registry = json.loads((repo_root / "profiles" / "registry.json").read_text())
    REGISTERED_PROFILES.update(entry["key"] for entry in registry["profiles"])


def _is_extension(name: str) -> bool:
    return name.split(".")[-1].startswith("x_")


def check_hint_names(names, where: str) -> list[str]:
    """CT-14: every request hint name is defined in the vocabulary or is an x_ extension."""
    if not VOCABULARY:
        return []
    known = VOCABULARY["requestHints"]
    return [f"CT-14: {where} uses request hint '{n}', which is not in the CXP vocabulary and is not an x_ extension"
            for n in names if n not in known and not _is_extension(n)]


def check_predicates(envelope: dict) -> list[str]:
    """CT-14: every relationship predicate is defined in the vocabulary or is an x_ extension."""
    if not VOCABULARY:
        return []
    known = VOCABULARY.get("predicates", {})
    return [f"CT-14: relationship predicate '{r.get('predicate')}' is not in the CXP vocabulary and is not an x_ extension"
            for r in envelope.get("subGraph", {}).get("relationships", [])
            if r.get("predicate") not in known and not str(r.get("predicate", "")).startswith("x_")]


def check_capability_document(doc: dict, schema: dict) -> list[str]:
    """CT-14: a capability document matches its schema and uses only defined names."""
    errors = []
    if HAS_JSONSCHEMA:
        for err in jsonschema.Draft202012Validator(schema).iter_errors(doc):
            errors.append(f"CT-14: SchemaError: {err.message} at {'/'.join(str(p) for p in err.path) or '(document)'}")
    errors.extend(check_hint_names(doc.get("supportedRequestHints", []), "supportedRequestHints"))
    for key in doc.get("supportedProfiles", []):
        if REGISTERED_PROFILES and key not in REGISTERED_PROFILES and not key.startswith("x_"):
            errors.append(f"CT-14: supportedProfiles lists '{key}', which is not in profiles/registry.json and is not an x_ extension")
    return errors


def _pointer(obj, pointer: str):
    """Resolve a JSON Pointer (RFC 6901); raise KeyError if it does not resolve."""
    cur = obj
    for part in pointer.lstrip("/").split("/") if pointer not in ("", "/") else []:
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            cur = cur[int(part)]
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise KeyError(pointer)
    return cur


def check_identity(envelope: dict) -> list[str]:
    """CT-17: identity correlation and overlaps are auditable (RFC 0005).

    * every sameAs link names who asserted it and how, with a method from the vocabulary or an x_ extension;
    * an overlap names an entity in the sub-graph and offers at least two different values;
    * a resolved overlap names a survivor among its candidates, and the entity carries the survivor's value;
    * a conflict names no survivor, and the entity leaves the attribute out."""
    errors = []
    sub = envelope.get("subGraph", {})
    nodes = {n.get("id"): n for n in [sub.get("rootAnchor", {}), *sub.get("entities", [])]}
    methods = set(VOCABULARY.get("assertionMethods", {}))
    for rel in sub.get("relationships", []):
        if rel.get("predicate") != "sameAs":
            continue
        a = rel.get("assertion")
        if not a or not a.get("assertedBy") or not a.get("method"):
            errors.append(f"CT-17: sameAs {rel.get('sourceId')} -> {rel.get('targetId')} does not say who asserted it and how")
        elif methods and a["method"] not in methods and not _is_extension(a["method"]):
            errors.append(f"CT-17: sameAs assertion method '{a['method']}' is not in the CXP vocabulary and is not an x_ extension")
    for ov in envelope.get("overlaps", []):
        where = f"overlap on {ov.get('entityId')}{ov.get('attribute')}"
        node = nodes.get(ov.get("entityId"))
        if node is None:
            errors.append(f"CT-17: {where} names an entity that is not in the sub-graph")
            continue
        cands = ov.get("candidates", [])
        values = [json.dumps(c.get("value"), sort_keys=True) for c in cands]
        if len(set(values)) < 2:
            errors.append(f"CT-17: {where} lists no disagreement: every candidate has the same value")
        res = ov.get("resolution", {})
        if res.get("status") == "resolved":
            survivor = next((c for c in cands if c.get("from") == res.get("survivorFrom")), None)
            if survivor is None:
                errors.append(f"CT-17: {where} is resolved but survivorFrom is not one of its candidates")
                continue
            try:
                carried = _pointer(node, ov.get("attribute", ""))
            except (KeyError, IndexError, ValueError):
                errors.append(f"CT-17: {where} is resolved but the entity has no value at that attribute")
                continue
            if carried != survivor.get("value"):
                errors.append(f"CT-17: {where} is resolved in favour of {survivor.get('from')} but the entity carries a different value")
        elif res.get("status") == "conflict":
            if res.get("survivorFrom"):
                errors.append(f"CT-17: {where} is a conflict but names a survivor")
            try:
                _pointer(node, ov.get("attribute", ""))
                errors.append(f"CT-17: {where} is a conflict but the entity still carries a value for it")
            except (KeyError, IndexError, ValueError):
                pass
    return errors


def check_invariants(envelope: dict) -> list[str]:
    errors = []
    if envelope.get("cxpVersion") != SPEC_VERSION:
        errors.append(f"CT-02: Invalid cxpVersion '{envelope.get('cxpVersion')}', expected '{SPEC_VERSION}'")

    sub = envelope.get("subGraph", {})
    constraints = envelope.get("constraints", {})
    max_hops = constraints.get("maxHops", 8)

    for ent in sub.get("entities", []):
        hd = ent.get("hopDistance", 0)
        if not (1 <= hd <= max_hops):
            errors.append(f"CT-04/CT-08: Entity '{ent.get('id')}' hopDistance {hd} exceeds bound [1..{max_hops}]")

    valid_states = {"verifiedByLineage", "unverifiedException", "declaredDependency", "promised"}
    for rel in sub.get("relationships", []):
        vs = rel.get("verificationState")
        if vs not in valid_states:
            errors.append(f"CT-07: Relationship '{rel.get('predicate')}' has invalid verificationState '{vs}'")

    disclosure_mode = constraints.get("disclosureMode")
    excluded = envelope.get("manifest", {}).get("excluded", [])
    if disclosure_mode == "count_only":
        for item in excluded:
            if "id" in item:
                errors.append("CT-06: Existence leak! Excluded item leaked 'id' under count_only mode")
    elif disclosure_mode == "opaque_filtered" and excluded:
        errors.append("CT-06: Existence leak! Excluded list must be empty under opaque_filtered mode")

    caps = envelope.get("sourceCapabilities")
    if caps:
        if caps.get("sourceTier") == "Tier1_File" and caps.get("temporalCompleteness") == "bi_temporal":
            errors.append("CT-03: Tier1_File source should not claim bi_temporal completeness without history store")

    errors.extend(check_request_handling(envelope))
    errors.extend(check_hint_names(envelope.get("requestHandling", {}), "requestHandling"))
    errors.extend(check_predicates(envelope))
    errors.extend(check_fingerprint(envelope))
    errors.extend(check_budget(envelope))
    errors.extend(check_identity(envelope))
    errors.extend(check_hint_names((caps or {}).get("supportedRequestHints", []), "sourceCapabilities.supportedRequestHints"))
    return errors


PROFILE_VALIDATORS: dict = {}


def report(name: str, errors: list[str], expect_valid: bool) -> bool:
    if expect_valid:
        if errors:
            print(f"[FAIL] {name} (expected VALID):")
            for e in errors:
                print(f"       - {e}")
            return False
        print(f"[PASS] {name}")
        return True
    if not errors:
        print(f"[FAIL] {name} (expected INVALID, but passed all checks)")
        return False
    print(f"[PASS] {name} (correctly rejected: {errors[0]})")
    return True


def validate_capabilities_file(filepath: Path, schema: dict, expect_valid: bool = True) -> bool:
    doc = json.loads(filepath.read_text())
    return report("capabilities/" + filepath.name, check_capability_document(doc, schema), expect_valid)


def validate_file(filepath: Path, schema: dict, expect_valid: bool = True) -> bool:
    data = json.loads(filepath.read_text())
    errors = []

    if HAS_JSONSCHEMA:
        validator = jsonschema.Draft202012Validator(schema)
        for err in validator.iter_errors(data):
            errors.append(f"SchemaError: {err.message} at {'/'.join(str(p) for p in err.path)}")

    errors.extend(check_invariants(data))
    errors.extend(check_profiles(data, PROFILE_VALIDATORS))
    return report(filepath.name, errors, expect_valid)


def main():
    parser = argparse.ArgumentParser(description="CXP v0.2 Conformance Test Runner")
    parser.add_argument("--level", choices=["1", "2"], default="2", help="Target conformance level (1 or 2)")
    parser.add_argument("--file", type=Path, help="Validate a single custom CXP envelope JSON file")
    parser.add_argument("--capabilities", type=Path, help="Validate a single capability document JSON file")
    parser.add_argument("--vendor-registry", type=Path, action="append", default=[],
                        help="Extra vendor extension registry (same shape as vendorExtensions in profiles/registry.json); repeatable")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    schema_path = repo_root / "spec" / "cxp-v0.2-envelope.schema.json"
    schema = json.loads(schema_path.read_text())
    PROFILE_VALIDATORS.update(load_profile_validators(repo_root))
    load_vocabulary(repo_root)
    caps_schema = json.loads((repo_root / "spec" / "cxp-v0.2-capabilities.schema.json").read_text())
    EXTENSION_POINTS.update(load_extension_points(repo_root))
    VENDOR_VALIDATORS.update(load_vendor_validators(repo_root, args.vendor_registry))

    if not HAS_JSONSCHEMA:
        print("Note: 'jsonschema' package not installed; running built-in semantic invariant checks.\n")

    if args.capabilities:
        sys.exit(0 if validate_capabilities_file(args.capabilities, caps_schema) else 1)

    if args.file:
        ok = validate_file(args.file, schema, expect_valid=True)
        sys.exit(0 if ok else 1)

    valid_dir = repo_root / "conformance" / "fixtures" / "valid"
    invalid_dir = repo_root / "conformance" / "fixtures" / "invalid"

    all_passed = True
    print(f"=== Running CXP v0.2 Conformance Suite (Level {args.level}) ===")
    for f in sorted(valid_dir.glob("*.json")):
        if args.level == "1" and f.name.startswith("ct09_"):
            print(f"[SKIP] {f.name} (Level 2 temporal test)")
            continue
        if not validate_file(f, schema, expect_valid=True):
            all_passed = False

    for f in sorted(invalid_dir.glob("*.json")):
        if not validate_file(f, schema, expect_valid=False):
            all_passed = False

    caps_dir = repo_root / "conformance" / "fixtures" / "capabilities"
    for f in sorted((caps_dir / "valid").glob("*.json")):
        if not validate_capabilities_file(f, caps_schema, expect_valid=True):
            all_passed = False
    for f in sorted((caps_dir / "invalid").glob("*.json")):
        if not validate_capabilities_file(f, caps_schema, expect_valid=False):
            all_passed = False

    print("\nResult:", "ALL CONFORMANCE CHECKS PASSED" if all_passed else "CONFORMANCE FAILURES DETECTED")
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()

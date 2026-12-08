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


def check_invariants(envelope: dict) -> list[str]:
    errors = []
    if envelope.get("cxpVersion") != "0.1.0":
        errors.append(f"CT-02: Invalid cxpVersion '{envelope.get('cxpVersion')}', expected '0.1.0'")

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

    return errors


def validate_file(filepath: Path, schema: dict, expect_valid: bool = True) -> bool:
    data = json.loads(filepath.read_text())
    errors = []

    if HAS_JSONSCHEMA:
        validator = jsonschema.Draft202012Validator(schema)
        for err in validator.iter_errors(data):
            errors.append(f"SchemaError: {err.message} at {'/'.join(str(p) for p in err.path)}")

    errors.extend(check_invariants(data))

    if expect_valid:
        if errors:
            print(f"[FAIL] {filepath.name} (expected VALID):")
            for e in errors:
                print(f"       - {e}")
            return False
        print(f"[PASS] {filepath.name}")
        return True
    else:
        if not errors:
            print(f"[FAIL] {filepath.name} (expected INVALID, but passed all checks)")
            return False
        print(f"[PASS] {filepath.name} (correctly rejected: {errors[0]})")
        return True


def main():
    parser = argparse.ArgumentParser(description="CXP v0.1 Conformance Test Runner")
    parser.add_argument("--level", choices=["1", "2"], default="2", help="Target conformance level (1 or 2)")
    parser.add_argument("--file", type=Path, help="Validate a single custom CXP envelope JSON file")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    schema_path = repo_root / "spec" / "cxp-v0.1-envelope.schema.json"
    schema = json.loads(schema_path.read_text())

    if not HAS_JSONSCHEMA:
        print("Note: 'jsonschema' package not installed; running built-in semantic invariant checks.\n")

    if args.file:
        ok = validate_file(args.file, schema, expect_valid=True)
        sys.exit(0 if ok else 1)

    valid_dir = repo_root / "conformance" / "fixtures" / "valid"
    invalid_dir = repo_root / "conformance" / "fixtures" / "invalid"

    all_passed = True
    print(f"=== Running CXP v0.1 Conformance Suite (Level {args.level}) ===")
    for f in sorted(valid_dir.glob("*.json")):
        if args.level == "1" and f.name.startswith("ct09_"):
            print(f"[SKIP] {f.name} (Level 2 temporal test)")
            continue
        if not validate_file(f, schema, expect_valid=True):
            all_passed = False

    for f in sorted(invalid_dir.glob("*.json")):
        if not validate_file(f, schema, expect_valid=False):
            all_passed = False

    print("\nResult:", "ALL CONFORMANCE CHECKS PASSED" if all_passed else "CONFORMANCE FAILURES DETECTED")
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
